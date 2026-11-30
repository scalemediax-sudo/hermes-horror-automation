"""Turn locator timeouts into explicit recovery instructions, without clicking for the agent."""
from collections import OrderedDict
import threading
import time

_failures=OrderedDict()
_lock=threading.Lock()


def _key(server,tool,args):
    if server!='playwright' or tool!='browser_click':return None
    ref=args.get('ref') or args.get('target')
    return (server,str(ref)) if ref else None


def guidance(error,repeat=False):
    return {'error':error,
            'recovery_required':True,
            'same_locator_retry_blocked':repeat,
            'next_steps':[
                'Do not stop solely because the locator timed out, and do not repeat that same locator click.',
                'First inspect existing projects/jobs/cards: the previous click may already have acted. Never duplicate project creation or generation.',
                'Read docs/flow-click-recovery.md. Take a fresh browser_snapshot and browser_take_screenshot in the same tab. Inspect the returned image pixels; a file path alone is not visual evidence.',
                'Verify the exact intended control is visible, enabled, unobstructed and its current viewport coordinates are known. Use read-only hit testing; do not modify the page.',
                'Only if no prior action/submission is pending or ambiguous, use the registered browser_mouse_click_xy tool once. Its coordinates must come from the current verified viewport; never guess or copy from an old screenshot.',
                'Alternatively use ordinary Tab navigation and Enter/Space only after confirming focus is on that enabled control. Do not combine both activation methods.',
                'Verify actual navigation/project ID or generation job receipt afterward. If recovery returns stop_recovery or foreground_required, checkpoint and end this recovery episode. Send one actionable request and wait for the user; do not try another mouse/key call, bringToFront or navigation to repair focus.'
            ],
            'never':['JavaScript .click()','force clicks','altering disabled controls','repeated unknown submissions'],
            'note':'This response guides recovery. No fallback click or generation has been performed.'}


def before_call(server,tool,args):
    key=_key(server,tool,args)
    if key is None:return None
    with _lock:
        stamp=_failures.get(key)
    if stamp is not None and time.monotonic()-stamp<60:
        return guidance('The same target recently timed out. Use verified screenshot/mouse recovery instead of another identical locator attempt.',repeat=True)
    return None


def on_error(server,tool,args,error):
    key=_key(server,tool,args)
    lower=error.lower()
    if key is None or not ('timeout' in lower and any(word in lower for word in ('visible','enabled','stable','locator','aria-ref'))):
        return {'error':error}
    with _lock:
        _failures[key]=time.monotonic();_failures.move_to_end(key)
        while len(_failures)>256:_failures.popitem(last=False)
    return guidance(error)
