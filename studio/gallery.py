"""One user-facing scene-image checkpoint, bound to current input files."""
from contextlib import ExitStack
import json
import re
from . import core as c


def manifest(path, plan, state):
    c.approved(plan, state)
    scenes = []
    for scene in plan['scenes']:
        n = scene['scene']
        asset = state.get('assets', {}).get(f'opening-{n:03}', {})
        c.need(asset.get('plan_sha256') == c.plan_hash(plan), f'Scene {n}: opening image not ready')
        file = c.checked_file(path, asset)
        scenes.append({'scene':n, 'file':str(file), 'sha256':c.digest(file),
                       'input_sha256':c.input_fingerprint(path, plan, state, n)})
    digest = c.plan_hash({'title':plan['title'], 'scenes':scenes})
    return {'id':digest, 'title':plan['title'], 'scenes':scenes}


def prepare(path, plan, state):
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


def decide(path, plan, state, text, *, actor, owner):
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


def send(path, plan, state, api, owner):
    c.need(bool(owner), 'Bind the Telegram owner during onboarding first')
    result = prepare(path, plan, state)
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
    if not checkpoint.get('controls_sent'):
        keyboard = {'keyboard':[[{'text':'Continue'},{'text':'Regenerate'}]],
                    'resize_keyboard':True, 'one_time_keyboard':True}
        api.call('sendMessage', {'chat_id':str(owner),
                 'text':'Review the scene images above. Continue to animate, or reply Regenerate 1, 3, 6 with the scene numbers you want replaced.',
                 'reply_markup':json.dumps(keyboard)})
        checkpoint['controls_sent'] = True
    checkpoint.update(status='awaiting_decision', at=c.now())
    c.update(path, state)
    return {'gallery_id':result['id'], 'scenes_sent':len(result['scenes']), 'waiting_for':'Continue or Regenerate scene numbers'}
