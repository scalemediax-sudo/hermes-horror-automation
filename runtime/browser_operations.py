"""Execute one observed operation; never turn a timeout into a blind retry."""
import asyncio
import uuid
from typing import Protocol
from runtime import flow_operations as flow
from studio.handoff import HandoffError


class BrowserPort(Protocol):
    async def call(self, name: str, arguments: dict) -> dict: ...


async def execute_operation(port: BrowserPort, request: dict) -> dict:
    result = {'schema': 'adaptive.v1', 'operation_id': request.get('operation_id') or uuid.uuid4().hex, 'status': 'blocked', 'evidence': {}, 'blocker': None}
    result['activation_method']='none'
    result['recovery_reason']='none'
    activated = False
    try:
        if request.get('operation') not in (*flow.LABELS, 'select_ingredient', 'inspect_job'):
            raise ValueError('Unsupported browser operation.')
        if request.get('mapping') and set(request['mapping']) != {'label', 'observation_id'}:
            raise ValueError('Coordinates, selectors and executable mappings are not accepted.')
        timeout = min(120, max(1, float(request.get('timeout_seconds', 45))))
        async with asyncio.timeout(timeout):
            before = await flow.prepare(port, request)
            result['evidence']=flow.safe_context(before)
            if request['operation'] == 'inspect_job':
                return {**result, **await flow.verify(port, request, before)}
            control = flow.target(before, request)
            activated = True  # Cancellation from this point onward is an unknown outcome.
            result['activation_method']='locator'
            try:
                click = await port.call('browser_click', {'element': control['label'], 'ref': control['ref']})
            except Exception:
                click = {}  # Verify first, even when the RPC timed out after acting.
            if click.get('input_not_attempted') is True:activated=False
            if click.get('input_not_attempted') is True or click.get('error') or click.get('isError'):
                result['recovery_reason']='visibility' if 'observed_visibility' in click else 'actionability'
            if request['operation']=='download_original':
                download=flow.downloaded_file(click,request,before)
                if download:return {**result,'status':'confirmed','evidence':download}
            outcome = await flow.verify(port, request, before)
            if outcome['status'] == 'confirmed':
                return {**result, **outcome}
            # Only a structured guarantee that no input occurred permits a second activation.
            if click.get('input_not_attempted') is True:
                fresh = await flow.observe(port, request)
                if not fresh.get('visible') or not fresh.get('focused') or not flow.intended_context(fresh,request) or fresh['jobs'] != before['jobs']:
                    return {**result,'status':'blocked','blocker':'No activation occurred; restore the intended composer before retry.'}
                target = flow.target(fresh, request)
                shot=await port.call('browser_take_screenshot', {'fullPage': False})
                if shot.get('isError') or not any(b.get('type')=='image' and b.get('data') for b in shot.get('content',[])):
                    return {**result,'status':'blocked','blocker':'No activation occurred; a current screenshot was not obtained.'}
                current=await flow.observe(port,request)
                if not current.get('visible') or not current.get('focused') or not flow.intended_context(current,request) or any(current.get(k)!=fresh.get(k) for k in ('viewport','controls','jobs','selected_media_id')):
                    return {**result,'status':'blocked','blocker':'No activation occurred; page changed after screenshot.'}
                x, y, w, h = target['rect']; x += w / 2; y += h / 2
                width, height = fresh['viewport']
                if not (0 <= x < width and 0 <= y < height):
                    return {**result, **outcome}
                # Match the current element label and reject overlays at the click point.
                import json
                script = '''() => { const e=document.elementFromPoint(%s,%s);const b=e?.closest('button,[role="button"]');return {horrorHitTest:true,ok:!!b && !b.disabled && b.getAttribute('aria-disabled')!=='true' && (b.getAttribute('aria-label')||b.innerText||'').trim()===%s};}''' % (json.dumps(x), json.dumps(y), json.dumps(target['label']))
                hit = flow.marked_result(await port.call('browser_evaluate', {'function': script}), 'horrorHitTest')
                if hit.get('ok') is True:
                    activated=True;result['activation_method']='mouse'
                    second=await port.call('browser_mouse_click_xy', {'x': x, 'y': y})
                    if second.get('input_not_attempted') is True:
                        activated=False
                        return {**result,'status':'blocked','blocker':'Both activations were prevented; restore the existing browser window.'}
                    outcome = await flow.verify(port, request, before)
                else:return {**result,'status':'blocked','blocker':'No activation occurred; current target hit test failed.'}
            return {**result, **outcome}
    except HandoffError as error:
        result.update(status='unknown' if activated else 'blocked',code=error.code,blocker=str(error),input_not_attempted=not activated)
        return result
    except (Exception, asyncio.CancelledError) as error:
        # Do not serialize raw tool errors, which may contain signed URLs/account payloads.
        result.update(status='unknown' if activated else 'blocked', blocker='Operation interrupted; reconcile before retry.' if activated else 'Browser precondition failed; inspect the intended visible Flow composer and saved ingredients.')
        return result
