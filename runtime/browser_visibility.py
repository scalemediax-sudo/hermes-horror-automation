"""Separate page-scoped element input from foreground-only pointer/key recovery."""
import json
import re

INPUT_TOOLS={'browser_click','browser_mouse_click_xy','browser_type','browser_fill_form','browser_press_key'}
FOREGROUND_TOOLS={'browser_mouse_click_xy','browser_press_key','browser_mouse_move_xy',
                  'browser_mouse_drag_xy','browser_mouse_down','browser_mouse_up','browser_mouse_wheel',
                  'browser_keydown','browser_keyup'}
VISIBILITY_FUNCTION='''() => ({
    horrorStudioVisibility: true,
    visibilityState: document.visibilityState,
    hasFocus: document.hasFocus()
})'''


async def ensure_visible(session):
    tabs=await session.call_tool('browser_tabs',arguments={'action':'list'})
    if getattr(tabs,'isError',False):return {'error':'Could not inspect controlled browser tabs. No input was attempted.'}
    text='\n'.join(getattr(block,'text','') or '' for block in (getattr(tabs,'content',[]) or []))
    matches=re.findall(r'^- (\d+): \(current\)',text,re.M)
    if len(matches)!=1:return {'error':'Current controlled tab was not identified uniquely. No input was attempted. Select the intended existing project tab first.'}
    # MCP's current tab is its own target, not the user's selected Chrome tab.
    # Selecting it here calls bringToFront and steals focus; observation must
    # never activate a page as a side effect.
    probe=await session.call_tool('browser_evaluate',arguments={'function':VISIBILITY_FUNCTION})
    return visibility_error(probe)


async def ensure_input(session,tool_name,args=None):
    if tool_name not in FOREGROUND_TOOLS:
        return None  # Locator clicks/fills act on MCP's controlled page.
    return await ensure_visible(session)


def visibility_error(result):
    if getattr(result,'isError',False):
        return {'error':'Browser visibility preflight failed. No input was attempted.',
                'code':'visibility_unconfirmed','stop_recovery':True,'checkpoint_required':True,
                'resume_when':'visibility_evidence_restored',
                'next_step':'Checkpoint and end recovery. Inspect the existing browser connection before further input; do not assume a hidden page or retry focus navigation without evidence.'}
    # MCP wraps a run-code return value in human-readable content. Decode only
    # the explicit marker object, never infer visibility from arbitrary prose.
    decoder=json.JSONDecoder()
    for block in getattr(result,'content',[]) or []:
        text=getattr(block,'text','') or ''
        for index,char in enumerate(text):
            if char!='{':continue
            try:value,_=decoder.raw_decode(text[index:])
            except ValueError:continue
            if not isinstance(value,dict) or value.get('horrorStudioVisibility') is not True:continue
            if value.get('visibilityState')=='visible' and value.get('hasFocus') is True:return None
            return {'error':'Foreground-only recovery needs the controlled page visible and focused. No input was attempted and no tab was activated.',
                    'code':'foreground_required', 'stop_recovery':True, 'checkpoint_required':True,
                    'resume_when':'user_restored_window',
                    'observed_visibility':value.get('visibilityState'),'observed_focus':value.get('hasFocus'),
                    'next_step':'End this recovery episode and save the checkpoint. Send one actionable foreground request, then wait. Do not try another mouse/key action, bringToFront, tab selection or navigation to repair focus. After the user restores the existing window, re-observe and reconcile unknown jobs before acting.'}
    return {'error':'Browser visibility was not confirmed. No input was attempted.',
            'code':'visibility_unconfirmed','stop_recovery':True,'checkpoint_required':True,
            'resume_when':'visibility_evidence_restored',
            'next_step':'Checkpoint and end recovery. Inspect the controlled tab before further input. A successful snapshot does not prove the page is rendering; do not repeat mouse/key calls or focus navigation.'}
