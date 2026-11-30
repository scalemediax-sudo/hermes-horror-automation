"""Schema-aware input using the existing selected MCP page, without OS focus.

Call ``call_browser_tool`` under the caller's existing server._rpc_lock, after
production/security guards. It accepts ordinary browser arguments, never code.
An uncertain keyboard activation is terminal: reconcile before any new input.
"""
import json
import re
from types import SimpleNamespace
from urllib.parse import urlsplit

REF = re.compile(r'(?:f[0-9]+)?e[0-9]+\Z')
FLOW_PATH = re.compile(r'/fx/(?:[a-z]{2}(?:-[A-Za-z]{2})?/)?tools/flow(?:/project/[A-Za-z0-9_-]+)?/?\Z')
PROJECT_PATH = re.compile(r'/(?:project/[A-Za-z0-9_-]+(?:/edit/[A-Za-z0-9_-]+)?/?)?\Z')


def _get(value, key, default=None):
    return value.get(key, default) if isinstance(value, dict) else getattr(value, key, default)


def _schema(server, name):
    matches=[item for item in getattr(server, '_tools', []) if _get(item, 'name')==name]
    return _get(matches[0], 'inputSchema', {}) if len(matches)==1 else {}


def normalize_browser_arguments(server, name, arguments):
    """Translate only ref/target aliases using this connection's discovered schema.

    Both spellings are accepted only for exact snapshot refs. Never reinterpret
    model-provided selector or evaluator text as a reference.
    """
    args=dict(arguments)
    if name not in {'browser_click','browser_type'}: return args
    schema=_schema(server,name)
    props=schema.get('properties',{})
    candidates=[key for key in ('ref','target') if props.get(key,{}).get('type')=='string']
    required=schema.get('required',[])
    required_candidates=[key for key in candidates if key in required]
    if len(required_candidates)==1: field=required_candidates[0]
    elif len(candidates)==1: field=candidates[0]
    else: raise ValueError('Browser target input schema is unavailable or ambiguous; refresh the existing MCP connection.')
    values=[args[key] for key in ('ref','target') if key in args]
    if not values or any(not isinstance(value,str) or not REF.fullmatch(value) for value in values):
        raise ValueError('Browser input requires one exact snapshot reference (eN or fNeN).')
    if len(set(values))!=1: raise ValueError('Conflicting browser target references.')
    args.pop('ref',None)
    args.pop('target',None)
    args[field]=values[0]
    if any(key not in args for key in required): raise ValueError('Required browser input argument is missing.')
    types={'string':str,'boolean':bool,'array':list,'object':dict,'number':(int,float),'integer':int}
    for key,value in args.items():
        spec=props.get(key)
        if spec is None:
            raise ValueError('Browser input argument is absent from discovered schema.')
        expected=types.get(spec.get('type'))
        if expected and (not isinstance(value,expected) or (isinstance(value,bool) and spec.get('type') in {'integer','number'})):
            raise ValueError('Browser input argument type differs from discovered schema.')
        if 'enum' in spec and value not in spec['enum']:
            raise ValueError('Browser input argument differs from discovered enum.')
    return args


def _flow_url(value):
    try: parsed=urlsplit(value)
    except ValueError: return False
    return (parsed.scheme=='https' and parsed.username is None and
            ((parsed.netloc=='labs.google' and bool(FLOW_PATH.fullmatch(parsed.path))) or
             (parsed.netloc in {'flow.google.com','flow.google'} and bool(PROJECT_PATH.fullmatch(parsed.path)))))


def button_activation_code(ref, expected_url):
    """Generate fixed bounded Playwright code; all substitutions are JSON data."""
    if not isinstance(ref,str) or not REF.fullmatch(ref) or not _flow_url(expected_url):
        raise ValueError('Exact ref and intended Flow URL required.')
    return '''async (page) => {
  const {expected, ref} = INPUT_DATA;
  const out = status => ({horrorButtonInput:true, status});
  if (page.url() !== expected) return out('page_changed');
  const button = page.getByRef(ref);
  if (await button.count() !== 1) return out('not_unique');
  const info = await button.evaluate(node => ({
    button: node.tagName === 'BUTTON',
    url: node.ownerDocument.location.href,
    disabled: node.disabled === true || node.getAttribute('aria-disabled') === 'true',
    blocked: !!node.closest('[inert]') ||
      Array.from(node.ownerDocument.querySelectorAll('dialog[open],[role="dialog"][aria-modal="true"]'))
        .some(dialog => { const r = dialog.getBoundingClientRect(); return r.width > 0 && r.height > 0 && !dialog.contains(node); })
  }), undefined, {timeout:1000});
  if (info.url !== expected) return out('frame_changed');
  if (!info.button) return out('not_button');
  if (info.disabled || info.blocked || !await button.isEnabled({timeout:1000})) return out('disabled');
  if (!await button.isVisible()) return out('hidden');
  if (page.url() !== expected) return out('page_changed');
  await button.press('Enter', {timeout:3000});
  return out('activated');
}'''.replace('INPUT_DATA',json.dumps({'expected':expected_url,'ref':ref}))


def _texts(result):
    return '\n'.join(_get(block,'text','') or '' for block in _get(result,'content',[]) or [])


def _status(result):
    if _get(result,'isError',False): return None
    text=_texts(result)
    decoder=json.JSONDecoder()
    found=[]
    for index,char in enumerate(text):
        if char!='{': continue
        try: value,_=decoder.raw_decode(text[index:])
        except ValueError: continue
        if isinstance(value,dict) and value.get('horrorButtonInput') is True: found.append(value.get('status'))
    return found[0] if len(found)==1 else None


class _InputErrorResult:
    isError=True

    def __init__(self, value):
        self.content=[SimpleNamespace(type='text',text=json.dumps(value))]

    def model_dump(self):
        value=json.loads(self.content[0].text)
        return {'isError':True,'content':[{'type':'text','text':self.content[0].text}],**value}


def input_error_result(value):
    """MCP error envelope with checkpoint metadata retained for the controller."""
    return _InputErrorResult(value)


def _blocked(code, uncertain=False):
    value={'error':('Page-scoped input outcome is uncertain; inspect existing jobs before another activation.' if uncertain else
                    'Page-scoped input preflight blocked activation; capture a fresh snapshot before another input.'),
           'code':code,'stop_recovery':True,'checkpoint_required':True,
           'input_not_attempted':not uncertain,'resume_when':'existing_page_and_jobs_reconciled'}
    return input_error_result(value)


async def call_browser_tool(server, name, arguments, *, guard_submission=True):
    """Return MCP-shaped result; never click after any possibly sent Enter.

    A genuine enabled visible Flow HTML button receives one page-scoped Enter
    before any pointer operation. Nonbuttons retain normal click semantics.
    Missing optional code capability retains the original click behavior.
    """
    args=normalize_browser_arguments(server,name,arguments)
    unsafe_flow_input=(name in {'browser_mouse_click_xy','browser_mouse_down','browser_mouse_up'} or
        (name in {'browser_press_key','browser_keydown','browser_keyup'} and
         (args.get('key')==' ' or any(key in str(args.get('key','')).casefold() for key in ('enter','return','space')))) or
        (name=='browser_press_sequentially' and args.get('submit') is True))
    if guard_submission and unsafe_flow_input:
        snapshot=await server.session.call_tool('browser_snapshot',arguments={})
        urls=re.findall(r'^- Page URL: (\S+)\s*$',_texts(snapshot),re.M)
        if _get(snapshot,'isError',False) or len(urls)!=1:return _blocked('page_unconfirmed')
        if _flow_url(urls[0]):
            return input_error_result({'error':'Use the exact Flow control reference through browser_click; raw keyboard/pointer activation cannot bypass the reserved work packet.',
                'code':'use_page_scoped_control','input_not_attempted':True,'checkpoint_required':True})
    code_props=_schema(server,'browser_run_code_unsafe').get('properties',{})
    if name!='browser_click':
        return await server.session.call_tool(name,arguments=args)
    keyboard_eligible=(not args.get('doubleClick',False) and args.get('button','left')=='left' and
                       not args.get('modifiers') and code_props.get('code',{}).get('type')=='string')
    if not keyboard_eligible and not guard_submission:
        return await server.session.call_tool(name,arguments=args)
    if not _schema(server,'browser_snapshot'):
        return _blocked('snapshot_capability_unconfirmed')
    snapshot=await server.session.call_tool('browser_snapshot',arguments={})
    if _get(snapshot,'isError',False): return _blocked('snapshot_unconfirmed')
    urls=re.findall(r'^- Page URL: (\S+)\s*$',_texts(snapshot),re.M)
    if len(urls)!=1: return _blocked('page_unconfirmed')
    url=urls[0]
    if not _flow_url(url): return await server.session.call_tool(name,arguments=args)
    ref=args.get('target',args.get('ref'))
    if guard_submission:
        from runtime.production_guard import before_submission
        issue=await before_submission(server,_texts(snapshot),ref)
        if issue is not None: return input_error_result(issue)
    if not keyboard_eligible:
        return await server.session.call_tool(name,arguments=args)
    try:
        result=await server.session.call_tool('browser_run_code_unsafe',arguments={'code':button_activation_code(ref,url)})
    except Exception:
        return _blocked('page_input_uncertain',uncertain=True)
    status=_status(result)
    if status=='activated': return result
    if status=='not_button': return await server.session.call_tool(name,arguments=args)
    if status in {'page_changed','frame_changed','not_unique','disabled','hidden'}:
        if guard_submission:
            from runtime.production_guard import release_unattempted
            release_unattempted(_texts(snapshot),ref)
        return _blocked('page_input_'+status)
    return _blocked('page_input_uncertain',uncertain=True)
