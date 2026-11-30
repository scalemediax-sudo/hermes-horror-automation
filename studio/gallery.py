"""One user-facing scene-image checkpoint, bound to current input files."""
from contextlib import ExitStack
import json
import re
import secrets
from . import core as c


def manifest(path, plan, state):
    from runtime.run_lifecycle import require_active
    require_active(path)
    c.approved(plan, state)
    from runtime.asset_evidence import registered_asset_ready
    compiled_file=path.with_name('visual-prompts.json')
    c.need(compiled_file.exists(),'Compile original prompts before publishing the gallery')
    compiled=c.read(compiled_file)
    c.need(compiled.get('plan_sha256')==c.plan_hash(plan),'Gallery prompts changed; recompile and reconcile originals')
    scenes = []
    for scene in plan['scenes']:
        n = scene['scene']
        asset = state.get('assets', {}).get(f'opening-{n:03}', {})
        for key in [scene['background'],*scene['opening_characters'],f'opening-{n:03}']:
            c.need(registered_asset_ready(path,key,plan,state,compiled),f'Scene {n}: original download evidence missing or stale for {key}; reconcile the saved file before gallery delivery')
        c.need(asset.get('plan_sha256') == c.plan_hash(plan), f'Scene {n}: opening image not ready')
        file = c.checked_file(path, asset)
        scenes.append({'scene':n, 'file':str(file), 'sha256':c.digest(file),
                       'input_sha256':c.input_fingerprint(path, plan, state, n)})
    digest = c.plan_hash({'title':plan['title'], 'scenes':scenes})
    return {'id':digest, 'title':plan['title'], 'scenes':scenes}


def _prepare(path, plan, state):
    result = manifest(path, plan, state)
    old = state.get('gallery', {})
    if old.get('id') != result['id']:
        state['gallery'] = {'id':result['id'], 'status':'prepared', 'deliveries':{}, 'at':c.now()}
    c.save(path.parent/'scene-gallery.json', result)
    c.update(path, state)
    return result


def require_continue(path, plan, state):
    current = manifest(path, plan, state)
    approval = state.get('gallery', {})
    c.need(approval.get('status') == 'continued' and approval.get('id') == current['id'],
           'Scene images await gallery Continue or changed since Continue. No animation submitted.')
    return True


def _decide(path, plan, state, text, *, actor, owner):
    c.need(str(actor) == str(owner) and bool(owner), 'Gallery decision must come from the bound Telegram owner')
    current = manifest(path, plan, state)
    checkpoint = state.get('gallery', {})
    c.need(checkpoint.get('id') == current['id'] and checkpoint.get('status') == 'awaiting_decision',
           'Publish the current scene gallery before accepting a decision')
    message = text.strip()
    if message.lower() == 'continue':
        checkpoint.update(status='continued', actor=str(actor), at=c.now())
        c.update(path, state)
        return {'continue':True, 'next':'animation'}
    if message.lower() == 'regenerate':
        return {'continue':False, 'next':'Ask which scene numbers; for example Regenerate 1, 3, 6.'}
    match = re.fullmatch(r'regenerate\s+(\d+(?:\s*[, ]\s*\d+)*)', message, re.I)
    c.need(match, 'Reply Continue or Regenerate followed by scene numbers, for example Regenerate 1, 3')
    numbers = sorted({int(n) for n in re.findall(r'\d+', match[1])})
    valid = {s['scene'] for s in plan['scenes']}
    c.need(set(numbers) <= valid, 'Regenerate contains a scene number outside this project')
    for n in numbers:
        state.get('assets', {}).pop(f'opening-{n:03}', None)
        state.get('selections', {}).pop(str(n), None)
    checkpoint.update(status='regenerating', regenerate=numbers, deliveries={}, controls_sent=False, at=c.now())
    c.update(path, state)
    return {'continue':False, 'regenerate':numbers, 'next':'Regenerate only these scene openings, then publish a fresh gallery.'}


def keyboard(plan, checkpoint):
    """Compact revision-bound buttons; toggles never authorize regeneration."""
    prefix = f'hg:{checkpoint["callback_token"]}:{checkpoint.get("revision", 0)}:'
    selected = checkpoint.get('selected', [])
    buttons = [{'text': ('✓ ' if s['scene'] in selected else '') + str(s['scene']),
                'callback_data': prefix + 't' + str(s['scene'])} for s in plan['scenes']]
    return {'inline_keyboard': [buttons[n:n+5] for n in range(0, len(buttons), 5)] + [[
        {'text':'Regenerate selected', 'callback_data':prefix+'r'},
        {'text':'Continue', 'callback_data':prefix+'c'}]]}


def callback(path, data, *, owner, user_id, chat_id, chat_type, message_id, query_id):
    from runtime.run_lifecycle import require_active
    require_active(path)
    """Validate an actual callback and persist only the picker or final intent."""
    from runtime.operation_store import lock
    c.need(str(owner).isdigit() and str(user_id) == str(chat_id) == str(owner)
           and str(chat_type) == 'private', 'Only the bound owner in their private chat can use this gallery')
    match = re.fullmatch(r'hg:([0-9a-f]{16}):(\d+):(t\d+|r|c)', str(data))
    c.need(match and bool(query_id), 'Invalid gallery button')
    path, _, _ = c.project(path)
    with lock(path.parent):
        path, plan, state = c.project(path)
        checkpoint = state.get('gallery', {})
        current = manifest(path, plan, state)
        c.need(checkpoint.get('id') == current['id'] and checkpoint.get('status') == 'awaiting_decision',
               'This gallery is no longer current')
        action = match[3]
        revision = checkpoint.get('revision', 0)
        clicked_revision = int(match[2])
        # Rapid distinct taps can arrive from the same still-visible markup.
        # Permit older toggle revisions only for this exact current gallery;
        # a final decision must use the latest selection's revision.
        revision_valid = (clicked_revision <= revision if action.startswith('t')
                          else clicked_revision == revision)
        c.need(checkpoint.get('owner') == str(owner) and checkpoint.get('callback_token') == match[1]
               and str(checkpoint.get('controls_message_id')) == str(message_id)
               and revision_valid
               and not checkpoint.get('submitted_decision'), 'This gallery button has expired')
        seen = checkpoint.get('callback_queries', [])
        c.need(str(query_id) not in seen, 'This button press was already processed')
        selected = set(checkpoint.get('selected', []))
        decision = None
        if action.startswith('t'):
            number = int(action[1:])
            c.need(number in {s['scene'] for s in plan['scenes']}, 'Scene number outside this project')
            selected.symmetric_difference_update({number})
        elif action == 'r':
            c.need(selected, 'Select at least one scene first')
            decision = 'Regenerate ' + ', '.join(map(str, sorted(selected)))
        else:
            decision = 'Continue'
        checkpoint.update(selected=sorted(selected), revision=revision+1,
                          callback_queries=seen+[str(query_id)], at=c.now())
        if decision:
            checkpoint['submitted_decision'] = decision
        c.update(path, state)
        return {'decision':decision, 'keyboard':None if decision else keyboard(plan, checkpoint),
                'project':str(path), 'gallery_id':current['id']}


def _send(path, plan, state, api, owner):
    c.need(str(owner).isdigit(), 'Bind the Telegram owner during onboarding first')
    result = _prepare(path, plan, state)
    checkpoint = state['gallery']
    if checkpoint.get('status') == 'continued':
        return {'already_continued':True, 'gallery_id':result['id']}
    deliveries = checkpoint.setdefault('deliveries', {})
    for start in range(0, len(result['scenes']), 10):
        batch = result['scenes'][start:start+10]
        key = str(start)
        if key in deliveries:
            continue
        with ExitStack() as handles:
            files = {}
            media = []
            for item in batch:
                name = 'scene'+str(item['scene'])
                files[name] = (f'scene-{item["scene"]:03}.png', handles.enter_context(open(item['file'], 'rb')))
                media.append({'type':'photo', 'media':'attach://'+name,
                              'caption':f'{plan["title"]} — Scene {item["scene"]}'})
            if len(batch) == 1:
                attachment = next(iter(files.values()))
                response = api.call('sendPhoto', {'chat_id':str(owner),'caption':media[0]['caption']}, {'photo':attachment})
                ids = [response['message_id']]
            else:
                response = api.call('sendMediaGroup', {'chat_id':str(owner),'media':json.dumps(media)}, files)
                ids = [m['message_id'] for m in response]
        deliveries[key] = ids
        c.update(path, state)
    if not checkpoint.get('controls_sent') or not checkpoint.get('callback_token') or not checkpoint.get('controls_message_id'):
        checkpoint.update(callback_token=secrets.token_hex(8), revision=0, selected=[], owner=str(owner))
        checkpoint.pop('submitted_decision', None)
        response = api.call('sendMessage', {'chat_id':str(owner),
                 'text':'All scene images are generated. Select scene numbers, then Regenerate selected, or Continue to animate. You can also type Continue or Regenerate 1, 3, 6.',
                 'reply_markup':json.dumps(keyboard(plan, checkpoint))})
        checkpoint['controls_message_id'] = response['message_id']
        checkpoint['controls_sent'] = True
    checkpoint.update(status='awaiting_decision', at=c.now())
    c.update(path, state)
    return {'gallery_id':result['id'], 'scenes_sent':len(result['scenes']), 'waiting_for':'Continue or Regenerate scene numbers'}


def _serialized(path, state, operation, *args, **kwargs):
    from runtime.operation_store import lock
    path, _, _ = c.project(path)
    with lock(path.parent):
        from runtime.run_lifecycle import require_active
        require_active(path)
        path, plan, latest = c.project(path)
        result = operation(path, plan, latest, *args, **kwargs)
        state.clear()
        state.update(latest)
        return result


def prepare(path, plan, state):
    return _serialized(path, state, _prepare)


def decide(path, plan, state, text, *, actor, owner):
    return _serialized(path, state, _decide, text, actor=actor, owner=owner)


def send(path, plan, state, api, owner):
    return _serialized(path, state, _send, api, owner)
