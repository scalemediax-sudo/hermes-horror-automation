"""Read-only Flow observation and narrow UI mappings. Unknown layouts fail closed."""
import hashlib
import json
import re

# DOM observation uses no private endpoints, cookies, tokens or page mutation.
OBSERVE = r'''() => {
  const label = e => e.getAttribute('aria-label') || e.innerText || e.getAttribute('placeholder') || '';
  const visible = e => {const r=e.getBoundingClientRect(); return r.width>0 && r.height>0 && getComputedStyle(e).visibility!=='hidden'};
  const controls = Array.from(document.querySelectorAll('button,[role="button"]')).map(e => {
    const r=e.getBoundingClientRect(), hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
    return {label:label(e).trim(),enabled:!e.disabled && e.getAttribute('aria-disabled')!=='true',visible:visible(e),
      unobstructed:!!hit && (e===hit || e.contains(hit)),rect:[r.x,r.y,r.width,r.height]};
  });
  const prompts=Array.from(document.querySelectorAll('textarea,[contenteditable="true"],[role="textbox"]')).filter(visible);
  const jobs=Array.from(document.querySelectorAll('[data-job-id],[data-generation-id],[data-media-id]')).map(e=>({
    id:e.getAttribute('data-job-id')||e.getAttribute('data-generation-id')||e.getAttribute('data-media-id'),
    status:e.getAttribute('data-status')||'observed'}));
  const attachments=Array.from(document.querySelectorAll('[data-ingredient-id],[data-attachment-id]')).filter(visible).map(e=>({
    id:e.getAttribute('data-ingredient-id')||e.getAttribute('data-attachment-id'),label:label(e).trim()}));
  return {horrorFlowObservation:true,project_id:(location.pathname.match(/\/project\/([a-zA-Z0-9-]+)/)||[])[1]||null,
    visible:document.visibilityState==='visible',focused:document.hasFocus(),
    prompt:prompts.length===1?(prompts[0].value??prompts[0].innerText):null,
    jobs,attachments,controls,alerts:Array.from(document.querySelectorAll('[role="alert"]')).map(e=>label(e).slice(0,240)),
    viewport:[innerWidth,innerHeight]};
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
    return {k: observation.get(k) for k in ('observation_id', 'project_id', 'visible', 'focused', 'viewport')}


async def prepare(port, request):
    before = await observe(port, request)
    if not before['visible'] or not before['focused']:
        raise ValueError('Restore and focus the selected existing browser window; no input attempted.')
    if request.get('project_id') and before['project_id'] != request['project_id']:
        raise ValueError('Selected tab is not the intended project.')
    if request['operation'] == 'submit_image':
        # Require actual IDs in the current composer, not typed @tags alone.
        expected = request.get('dependencies', {})
        actual = {x['id']: x['label'] for x in before['attachments']}
        if set(actual) != set(expected):
            raise ValueError('Composer reference IDs do not match required saved ingredients.')
        boxes = refs(before['snapshot'], 'textbox')
        if len(boxes) != 1:
            raise ValueError('Prompt composer was not uniquely identified.')
        result = await port.call('browser_type', {'element': 'current prompt composer', 'ref': boxes[0]['ref'],
                                                   'text': request['prompt'], 'submit': False})
        if result.get('error') or result.get('isError'):
            raise ValueError('Prompt entry failed; inspect composer before submitting.')
        before = await observe(port, request)
        if before['prompt'] != request['prompt'] or {x['id'] for x in before['attachments']} != set(expected):
            raise ValueError('Entered prompt or actual saved ingredients changed during preparation.')
    return before


async def verify(port, request, before):
    after = await observe(port, request)
    evidence = safe_context(after)
    operation = request['operation']
    if operation == 'create_project':
        if after['project_id'] and after['project_id'] != before['project_id']:
            return {'status': 'confirmed', 'evidence': {**evidence, 'project_id': after['project_id']}}
    elif request.get('project_id') != after['project_id']:
        return {'status': 'unknown', 'evidence': evidence, 'blocker': 'Project changed during operation.'}
    elif operation == 'submit_image':
        previous = {j['id'] for j in before['jobs']}
        new = [j for j in after['jobs'] if j['id'] not in previous]
        if len(new) == 1:
            return {'status': 'confirmed', 'evidence': {**evidence, 'receipt': new[0]['id'], 'job_status': new[0]['status']}}
    elif operation == 'inspect_job':
        matches = [j for j in after['jobs'] if j['id'] == request.get('receipt')]
        if len(matches) == 1:
            return {'status': 'confirmed', 'evidence': {**evidence, 'receipt': matches[0]['id'], 'job_status': matches[0]['status']}}
    elif operation == 'select_ingredient':
        if request.get('ingredient_id') in {a['id'] for a in after['attachments']}:
            return {'status': 'confirmed', 'evidence': {**evidence, 'ingredient_id': request['ingredient_id']}}
    # Downloads need a file event and inspected original file, not an inferred DOM change.
    return {'status': 'unknown', 'evidence': evidence, 'blocker': 'Result not confirmed. Reconcile before another activation.'}
