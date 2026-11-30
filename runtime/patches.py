"""Narrow, idempotent adaptations for the pinned upstream Hermes source."""
from pathlib import Path


def apply(source):
    path = Path(source)/'tools/mcp_tool.py'
    text = path.read_text(encoding='utf-8')
    marker = '# Horror Studio: responsive application errors are not transport failures.'
    if marker not in text:
        old = '''                if "error" in parsed:
                    _bump_server_error(server_name)
                else:
                    _reset_server_error(server_name)  # success — reset'''
        new = '''                # Horror Studio: responsive application errors are not transport failures.
                _reset_server_error(server_name)'''
        if text.count(old) != 1:
            raise RuntimeError('Pinned Hermes MCP error-handler changed. Refusing an unverified patch.')
        text = text.replace(old,new,1)
    marker = '# Horror Studio: normalize explicit snapshot refs without guessing targets.'
    if marker not in text:
        old = '''        async def _call():
            async with server._rpc_lock:
                result = await server.session.call_tool(tool_name, arguments=args)'''
        new = '''        # Horror Studio: normalize explicit snapshot refs without guessing targets.
        if server_name == "playwright" and isinstance(args.get("target"), str):
            import re as target_re
            match = target_re.search(r"\\[ref=(e[0-9]+)\\]$", args["target"].strip())
            if match:
                args = {**args, "target": match.group(1)}

        async def _call():
            async with server._rpc_lock:
                result = await server.session.call_tool(tool_name, arguments=args)'''
        if text.count(old) != 1:
            raise RuntimeError('Pinned Hermes MCP dispatch changed. Refusing an unverified patch.')
        text = text.replace(old,new,1)
    path.write_text(text,encoding='utf-8')
    return {'application_errors_do_not_trip_transport_circuit':True,
            'explicit_snapshot_ref_normalization':True}
