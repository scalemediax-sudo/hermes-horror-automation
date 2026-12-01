"""Read-only Flow observation and narrow UI mappings. Unknown layouts fail closed."""
import hashlib
import json
import re
from studio.handoff import editor_text_matches,HandoffError

# DOM observation uses no private endpoints, cookies, tokens or page mutation.
OBSERVE = r'''() => {
  const label = e => e.getAttribute('aria-label') || e.innerText || e.getAttribute('placeholder') || '';
  const visible = e => {const r=e.getBoundingClientRect(); return r.width>0 && r.height>0 && getComputedStyle(e).visibility!=='hidden'};
  const controls = Array.from(document.querySelectorAll('button,[role="button"]')).map(e => {
    const r=e.getBoundingClientRect(), hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
    return {label:label(e).trim(),enabled:!e.disabled && e.getAttribute('aria-disabled')!=='true',visible:visible(e),
      unobstructed:!!hit && (e===hit || e.contains(hit)),rect:[r.x,r.y,r.width,r.height]};
  });
  const editors=Array.from(document.querySelectorAll('textarea,[contenteditable="true"],[role="textbox"]')).filter(visible);
  const named=editors.filter(e=>['What do you want to create?','What do you want to change?'].includes(e.getAttribute('aria-label')||e.getAttribute('data-placeholder')||e.getAttribute('placeholder')));
  const rich=editors.filter(e=>e.getAttribute('contenteditable')==='true');
  const prompts=named.length?named:rich.length===1?rich:editors;
  const jobs=Array.from(document.querySelectorAll('[data-job-id],[data-generation-id]')).map(e=>({
    id:e.getAttribute('data-job-id')||e.getAttribute('data-generation-id'),kind:'job',
    prompt:e.getAttribute('data-prompt'),prompt_sha256:e.getAttribute('data-prompt-sha256'),
    media_id:e.getAttribute('data-media-id'),status:e.getAttribute('data-status')||'observed'}));
  const attachments=Array.from(document.querySelectorAll('[data-ingredient-id],[data-attachment-id]')).filter(visible).map(e=>({
    id:e.getAttribute('data-ingredient-id')||e.getAttribute('data-attachment-id'),label:label(e).trim()}));
  const selected=Array.from(document.querySelectorAll('[role="dialog"] [data-media-id]')).filter(visible);
  return {horrorFlowObservation:true,origin:location.origin,project_id:(location.pathname.match(/\/project\/([a-zA-Z0-9-]+)/)||[])[1]||null,
    visible:document.visibilityState==='visible',focused:document.hasFocus(),
    prompt:prompts.length===1?(prompts[0].value??prompts[0].innerText):null,
    jobs,attachments,controls,alerts:Array.from(document.querySelectorAll('[role="alert"]')).map(e=>label(e).slice(0,240)),
    selected_media_id:selected.length===1?selected[0].getAttribute('data-media-id'):null,viewport:[innerWidth,innerHeight]};
}'''

LABELS = {'create_project': ('New project',), 'submit_image': ('Start generation', 'Generate'),
          'download_original': ('Download', 'Download image', 'Download original')}


def text_result(result):
    if not isinstance(result, dict):
        result = result.model_dump() if hasattr(result, 'model_dump') else {}
    return '\n'.join(b.get('text', '') for b in result.get('content', []) if b.get('type') == 'text')


def marked_result(result, marker):
    decoder = json.JSONDecoder()
    for match in re.finditer(r'\{', text_result(result)):
        try:
            value, _ = decoder.raw_decode(text_result(result)[match.start():])
        except ValueError:
            continue
        if isinstance(value, dict) and value.get(marker) is True:
            return value
    raise ValueError('Expected browser observation marker was not returned.')


async def observe(port, request):
    snapshot = text_result(await port.call('browser_snapshot', {}))
    value = marked_result(await port.call('browser_evaluate', {'function': OBSERVE}), 'horrorFlowObservation')
    value['snapshot'] = snapshot
    value['observation_id'] = hashlib.sha256((snapshot + json.dumps(value, sort_keys=True)).encode()).hexdigest()
    return value


def intended_context(observation, request):
    if observation.get('origin') not in ('https://flow.google.com','https://flow.google','https://labs.google'):
        return False
    # A background page may be hidden/unfocused while remaining the same
    # controlled project. Screen-coordinate recovery checks focus separately.
    if request.get('project_id') and observation.get('project_id')!=request['project_id']:
        return False
    if request['operation']=='submit_image':
        return editor_text_matches(request.get('prompt'),observation.get('prompt')) and {x['id'] for x in observation.get('attachments',[])}==set(request.get('dependencies',{}))
    if request['operation']=='download_original':
        return bool(request.get('media_id')) and observation.get('selected_media_id')==request['media_id']
    return True


def correlated_job(job, request):
    if job.get('kind')!='job':return False
    prompt=job.get('prompt');digest=job.get('prompt_sha256')
    if prompt is not None and not editor_text_matches(request.get('prompt'),prompt):return False
    if digest is not None and digest!=request.get('prompt_sha256'):return False
    return bool((prompt and editor_text_matches(request.get('prompt'),prompt)) or (digest and digest==request.get('prompt_sha256')))


def refs(snapshot, role, labels=None):
    found = []
    for line in snapshot.splitlines():
        match = re.search(r'\b' + re.escape(role) + r'(?: "([^"\n]*)")?[^\n]*?\[ref=((?:f\d+)?e\d+)\]', line)
        if match and '[disabled]' not in line and (labels is None or match[1] in labels):
            found.append({'label': match[1] or '', 'ref': match[2]})
    return found


def target(observation, request):
    operation = request['operation']
    mapping = request.get('mapping')
    if mapping:
        if set(mapping) != {'label', 'observation_id'} or mapping['observation_id'] != observation['observation_id']:
            raise ValueError('Mapping must contain only a label bound to this current observation.')
        labels = (mapping['label'],)
    else:
        labels = (request['ingredient_label'],) if operation == 'select_ingredient' else LABELS.get(operation, ())
    candidates = refs(observation['snapshot'], 'button', labels)
    if len(candidates) != 1:
        raise ValueError('Control missing or ambiguous; inspect the current layout and propose a fresh label mapping.')
    candidate = candidates[0]
    states = [x for x in observation['controls'] if x['label'] == candidate['label']]
    if len(states) != 1 or not all(states[0].get(k) is True for k in ('enabled', 'visible', 'unobstructed')):
        raise ValueError('Target is disabled, hidden, obstructed or ambiguous; no input attempted.')
    return {**candidate, **states[0]}


def safe_context(observation):
    return {k: observation.get(k) for k in ('observation_id', 'origin', 'project_id', 'visible', 'focused', 'viewport')}


async def prepare(port, request):
    before = await observe(port, request)
    if before.get('origin') not in ('https://flow.google.com','https://flow.google','https://labs.google'):
        raise HandoffError('flow_service_required')
    if request.get('project_id') and before['project_id'] != request['project_id']:
        raise ValueError('Selected tab is not the intended project.')
    if request['operation'] == 'submit_image':
        # Require actual IDs in the current composer, not typed @tags alone.
        expected = request.get('dependencies', {})
        actual = {x['id']: x['label'] for x in before['attachments']}
        if set(actual) != set(expected):
            raise HandoffError('composer_references_changed')
        boxes = refs(before['snapshot'], 'textbox',('What do you want to create?','What do you want to change?'))
        if not boxes:boxes=refs(before['snapshot'],'textbox')
        if len(boxes) != 1:
            raise HandoffError('prompt_composer_ambiguous')
        if before.get('prompt') is None:raise HandoffError('prompt_not_observed')
        if not editor_text_matches(request.get('prompt'),before.get('prompt')):
            result = await port.call('browser_type', {'element': 'current prompt composer', 'ref': boxes[0]['ref'],
                                                       'text': request['prompt'], 'submit': False})
            if result.get('error') or result.get('isError'):
                raise HandoffError('prompt_entry_failed')
            before = await observe(port, request)
        if before.get('origin') not in ('https://flow.google.com','https://flow.google','https://labs.google') or before.get('project_id')!=request.get('project_id'):
            raise HandoffError('browser_project_changed')
        if {x['id'] for x in before.get('attachments',[])}!=set(expected):raise HandoffError('composer_references_changed')
        if before.get('prompt') is None:raise HandoffError('prompt_not_observed')
        if not intended_context(before, request):
            raise HandoffError('prompt_changed')
    if request['operation']=='download_original' and not intended_context(before,request):
        raise ValueError('Open the exact selected media output before downloading.')
    return before


async def verify(port, request, before):
    after = await observe(port, request)
    evidence = safe_context(after)
    if after.get('origin') not in ('https://flow.google.com','https://flow.google','https://labs.google'):
        return {'status':'unknown','evidence':evidence,'blocker':'Browser left the intended Flow origin.'}
    operation = request['operation']
    if operation == 'create_project':
        if after['project_id'] and after['project_id'] != before['project_id']:
            return {'status': 'confirmed', 'evidence': {**evidence, 'project_id': after['project_id']}}
    elif request.get('project_id') != after['project_id']:
        return {'status': 'unknown', 'evidence': evidence, 'blocker': 'Project changed during operation.'}
    elif operation == 'submit_image':
        previous = {j['id'] for j in before['jobs']}
        new = [j for j in after['jobs'] if j['id'] not in previous and correlated_job(j,request)]
        if len(new) == 1:
            return {'status': 'confirmed', 'evidence': {**evidence, 'receipt': new[0]['id'], 'job_status': new[0]['status'],'media_id':new[0].get('media_id')}}
    elif operation == 'inspect_job':
        matches = [j for j in after['jobs'] if j['id'] == request.get('receipt')]
        if len(matches) == 1:
            return {'status': 'confirmed', 'evidence': {**evidence, 'receipt': matches[0]['id'], 'job_status': matches[0]['status'],'media_id':matches[0].get('media_id')}}
    elif operation == 'select_ingredient':
        if request.get('ingredient_id') in {a['id'] for a in after['attachments']}:
            return {'status': 'confirmed', 'evidence': {**evidence, 'ingredient_id': request['ingredient_id']}}
    # Downloads need a file event and inspected original file, not an inferred DOM change.
    return {'status': 'unknown', 'evidence': evidence, 'blocker': 'Result not confirmed. Reconcile before another activation.'}


def downloaded_file(result, request, before):
    """Pinned MCP emits this event only after download-finish. No cookie-based fetch."""
    from pathlib import Path
    from studio import core as c
    from runtime.media_files import validate_image_download
    matches=re.findall(r'^- Downloaded file [^\r\n]+ to "([^"\r\n]+)"$',text_result(result),re.M)
    if len(matches)!=1 or not intended_context(before,request):return None
    file=Path(matches[0])
    if not file.is_absolute() or not file.is_file():return None
    validate_image_download(file)
    return {'file':str(file),'sha256':c.digest(file),'media_id':request['media_id'],'project_id':request['project_id'],'download_event':True}
