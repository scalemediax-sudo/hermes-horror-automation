"""Supported page activation and read-only visibility evidence before browser input."""
import json
import re

INPUT_TOOLS={'browser_click','browser_mouse_click_xy','browser_type','browser_fill_form','browser_press_key'}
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
    # The pinned browser_tabs select implementation calls page.bringToFront().
    selected=await session.call_tool('browser_tabs',arguments={'action':'select','index':int(matches[0])})
    if getattr(selected,'isError',False):return {'error':'Could not activate the existing controlled tab. Restore its browser window; no input was attempted.'}
    probe=await session.call_tool('browser_evaluate',arguments={'function':VISIBILITY_FUNCTION})
    return visibility_error(probe)


def visibility_error(result):
    if getattr(result,'isError',False):
        return {'error':'Browser visibility preflight failed. No input was attempted.',
                'next_step':'Restore the selected existing browser window and select its controlled tab; do not create a new browser/profile or retry generation.'}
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
            return {'error':'Selected browser page is hidden or unfocused after activation. No input was attempted.',
                    'observed_visibility':value.get('visibilityState'),'observed_focus':value.get('hasFocus'),
                    'next_step':'Restore the existing browser window from minimized state and select its controlled tab. Re-observe before any action; do not resubmit an unknown job.'}
    return {'error':'Browser visibility was not confirmed. No input was attempted.',
            'next_step':'Inspect the controlled tab and restore its existing browser window. Do not assume a successful snapshot proves the page is rendering.'}
