"""Execute one observed operation; never turn a timeout into a blind retry."""
import asyncio
import uuid
from typing import Protocol
from runtime import flow_operations as flow


class BrowserPort(Protocol):
    async def call(self, name: str, arguments: dict) -> dict: ...


async def execute_operation(port: BrowserPort, request: dict) -> dict:
    result = {'schema': 'adaptive.v1', 'operation_id': uuid.uuid4().hex, 'status': 'blocked', 'evidence': {}, 'blocker': None}
    activated = False
    try:
        if request.get('operation') not in (*flow.LABELS, 'select_ingredient', 'inspect_job'):
            raise ValueError('Unsupported browser operation.')
        if request.get('mapping') and set(request['mapping']) != {'label', 'observation_id'}:
            raise ValueError('Coordinates, selectors and executable mappings are not accepted.')
        timeout = min(120, max(1, float(request.get('timeout_seconds', 45))))
        async with asyncio.timeout(timeout):
            before = await flow.prepare(port, request)
            if request['operation'] == 'inspect_job':
                return {**result, **await flow.verify(port, request, before)}
            control = flow.target(before, request)
            activated = True  # Cancellation from this point onward is an unknown outcome.
            try:
                click = await port.call('browser_click', {'element': control['label'], 'ref': control['ref']})
            except Exception:
                click = {}  # Verify first, even when the RPC timed out after acting.
            outcome = await flow.verify(port, request, before)
            if outcome['status'] == 'confirmed':
                return {**result, **outcome}
            # Only a structured guarantee that no input occurred permits a second activation.
            if click.get('input_not_attempted') is True:
                fresh = await flow.observe(port, request)
                if not fresh['visible'] or not fresh['focused'] or fresh['jobs'] != before['jobs']:
                    return {**result, **outcome}
                target = flow.target(fresh, request)
                await port.call('browser_take_screenshot', {'fullPage': False})
                x, y, w, h = target['rect']; x += w / 2; y += h / 2
                width, height = fresh['viewport']
                if not (0 <= x < width and 0 <= y < height):
                    return {**result, **outcome}
                # Match the current element label and reject overlays at the click point.
                import json
                script = '''() => { const e=document.elementFromPoint(%s,%s);const b=e?.closest('button,[role="button"]');return {horrorHitTest:true,ok:!!b && !b.disabled && b.getAttribute('aria-disabled')!=='true' && (b.getAttribute('aria-label')||b.innerText||'').trim()===%s};}''' % (json.dumps(x), json.dumps(y), json.dumps(target['label']))
                hit = flow.marked_result(await port.call('browser_evaluate', {'function': script}), 'horrorHitTest')
                if hit.get('ok') is True:
                    await port.call('browser_mouse_click_xy', {'element': target['label'], 'x': x, 'y': y})
                    outcome = await flow.verify(port, request, before)
            return {**result, **outcome}
    except (Exception, asyncio.CancelledError) as error:
        # Do not serialize raw tool errors, which may contain signed URLs/account payloads.
        result.update(status='unknown' if activated else 'blocked', blocker='Operation interrupted; reconcile before retry.' if activated else str(error)[:240])
        return result
