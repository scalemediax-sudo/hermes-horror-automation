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
    marker = '# Horror Studio: validate actual browser reference arguments.'
    if marker not in text:
        old = '''        async def _call():
            async with server._rpc_lock:
                result = await server.session.call_tool(tool_name, arguments=args)'''
        new = '''        # Horror Studio: validate actual browser reference arguments.
        if server_name == "playwright" and tool_name in (
            "browser_click", "browser_type", "browser_hover", "browser_select_option"
        ):
            import re as ref_re
            for key in ("ref", "target"):
                if key not in args:
                    continue
                value = args[key]
                if isinstance(value, str):
                    match = ref_re.search(r"\\[ref=(e[0-9]+)\\]$", value.strip())
                    if match:
                        value = match.group(1)
                if not isinstance(value, str) or not ref_re.fullmatch(r"e[0-9]+", value):
                    return json.dumps({"error": "Invalid browser reference. Take a fresh snapshot and copy its exact ref, such as e12. Put a human-readable description only in the element field if the tool schema asks for it. No browser action was attempted."})
                args = {**args, key: value}

        async def _call():
            async with server._rpc_lock:
                result = await server.session.call_tool(tool_name, arguments=args)'''
        if text.count(old)!=1:raise RuntimeError('Pinned Hermes MCP dispatch changed. Refusing an unverified browser-reference patch.')
        text=text.replace(old,new,1)
    # Upgrade previously applied ref guards too. Frame-scoped refs are present
    # in real snapshots (e.g. f1e393), not just top-document refs such as e12.
    for old_ref,new_ref in (
        ('[ref=(e[0-9]+)', '[ref=((?:f[0-9]+)?e[0-9]+)'),
        ('fullmatch(r"e[0-9]+", value)', 'fullmatch(r"(?:f[0-9]+)?e[0-9]+", value)'),
        ('such as e12.', 'such as e12 or f1e393.'),
    ):
        text=text.replace(old_ref,new_ref)
    marker='# Horror Studio: do not bypass browser actionability with synthetic clicks.'
    if marker not in text:
        old='''        async def _call():
            async with server._rpc_lock:
                result = await server.session.call_tool(tool_name, arguments=args)'''
        new='''        # Horror Studio: do not bypass browser actionability with synthetic clicks.
        if server_name == "playwright" and tool_name in ("browser_evaluate", "browser_run_code"):
            import re as code_re
            code = str(args.get("function") or args.get("code") or "")
            synthetic = code_re.search(r"\\.\\s*(?:click|dispatchEvent|requestSubmit)\\s*\\(", code)
            forced = code_re.search(r"force\\s*:\\s*true", code)
            if synthetic or forced:
                return json.dumps({"error": "Synthetic/forced browser submission is disabled for this workflow. Inspect a fresh snapshot and use browser_click with the exact ref. If it times out, collect read-only actionability and submission evidence; do not bypass disabled/hidden controls or repeat generation while queue state is unknown."})

        async def _call():
            async with server._rpc_lock:
                result = await server.session.call_tool(tool_name, arguments=args)'''
        if text.count(old)!=1:raise RuntimeError('Pinned Hermes dispatch changed. Refusing an unverified actionability patch.')
        text=text.replace(old,new,1)
    marker='# Horror Studio: route locator timeouts into verified recovery.'
    if marker not in text:
        old='''        async def _call():
            async with server._rpc_lock:
                result = await server.session.call_tool(tool_name, arguments=args)'''
        new='''        # Horror Studio: route locator timeouts into verified recovery.
        from runtime.browser_recovery import before_call as recovery_before_call
        recovery = recovery_before_call(server_name, tool_name, args)
        if recovery is not None:
            return json.dumps(recovery, ensure_ascii=False)

        async def _call():
            async with server._rpc_lock:
                result = await server.session.call_tool(tool_name, arguments=args)'''
        if text.count(old)!=1:raise RuntimeError('Pinned Hermes dispatch changed. Refusing unverified timeout routing.')
        text=text.replace(old,new,1)
        old='''                return json.dumps({
                    "error": _sanitize_error(
                        error_text or "MCP tool returned an error"
                    )
                }, ensure_ascii=False)'''
        new='''                from runtime.browser_recovery import on_error as recovery_on_error
                safe_error = _sanitize_error(error_text or "MCP tool returned an error")
                return json.dumps(recovery_on_error(server_name, tool_name, args, safe_error), ensure_ascii=False)'''
        if text.count(old)!=1:raise RuntimeError('Pinned Hermes error response changed. Refusing unverified recovery routing.')
        text=text.replace(old,new,1)
    marker='# Horror Studio: activate and verify rendering before browser input.'
    if marker not in text:
        old='''        async def _call():
            async with server._rpc_lock:
                result = await server.session.call_tool(tool_name, arguments=args)'''
        new='''        async def _call():
            async with server._rpc_lock:
                # Horror Studio: activate and verify rendering before browser input.
                from runtime.browser_visibility import INPUT_TOOLS, ensure_visible
                if server_name == "playwright" and tool_name in INPUT_TOOLS:
                    visibility_problem = await ensure_visible(server.session)
                    if visibility_problem is not None:
                        return json.dumps(visibility_problem, ensure_ascii=False)
                result = await server.session.call_tool(tool_name, arguments=args)'''
        if text.count(old)!=1:raise RuntimeError('Pinned Hermes dispatch changed. Refusing an unverified visibility preflight.')
        text=text.replace(old,new,1)
    # The installed package exposes an explicitly unsafe code-tool variant;
    # activation uses ordinary tab selection, not that arbitrary-code tool.
    text=text.replace('("browser_evaluate", "browser_run_code"):',
                      '("browser_evaluate", "browser_run_code", "browser_run_code_unsafe"):')
    # Upgrade the prior all-input focus guard as well as fresh installs. Keep
    # the RPC lock and existing safety guards; no foreground activation occurs.
    old='''                from runtime.browser_visibility import INPUT_TOOLS, ensure_visible
                if server_name == "playwright" and tool_name in INPUT_TOOLS:
                    visibility_problem = await ensure_visible(server.session)
                    if visibility_problem is not None:
                        return json.dumps(visibility_problem, ensure_ascii=False)'''
    new='''                from runtime.browser_visibility import ensure_input
                if server_name == "playwright":
                    visibility_problem = await ensure_input(server.session, tool_name, args)
                    if visibility_problem is not None:
                        return json.dumps({**visibility_problem, "input_not_attempted": True}, ensure_ascii=False)'''
    if old in text:
        if text.count(old)!=1:raise RuntimeError('Ambiguous pinned input guard. Refusing an unverified patch.')
        text=text.replace(old,new,1)
    elif new not in text:
        raise RuntimeError('Pinned input guard changed. Refusing an unverified background-input upgrade.')
    marker = '# Horror Studio: deliver screenshot pixels to the vision model, not Telegram.'
    if marker not in text:
        old = '''            parts: List[str] = []
            for block in (result.content or []):'''
        new = '''            # Horror Studio: deliver screenshot pixels to the vision model, not Telegram.
            if server_name == "playwright" and tool_name == "browser_take_screenshot":
                from runtime.browser_vision import screenshot_result
                return screenshot_result(result)
            parts: List[str] = []
            for block in (result.content or []):'''
        if text.count(old) != 1:
            raise RuntimeError('Pinned MCP image handling changed. Refusing an unverified screenshot patch.')
        text = text.replace(old, new, 1)
    marker = '# Horror Studio: use the discovered browser argument dialect.'
    if marker not in text:
        old = '        # Horror Studio: do not bypass browser actionability with synthetic clicks.'
        new = '''        # Horror Studio: use the discovered browser argument dialect.
        if server_name == "playwright" and tool_name in ("browser_click", "browser_type"):
            from runtime.browser_input import normalize_browser_arguments
            try:
                args = normalize_browser_arguments(server, tool_name, args)
            except ValueError as problem:
                return json.dumps({"error": str(problem), "input_not_attempted": True})
            if tool_name == "browser_type" and args.get("submit") is True:
                return json.dumps({"error": "Fill without submit, then activate the verified Generate button through the reserved work packet.", "input_not_attempted": True})

'''+old
        if text.count(old)!=1:raise RuntimeError('Pinned browser input guards changed. Refusing an unverified schema adaptation.')
        text=text.replace(old,new,1)
    marker = '# Horror Studio: page-scoped input and production guards.'
    if marker not in text:
        old = '                result = await server.session.call_tool(tool_name, arguments=args)'
        new = '''                # Horror Studio: page-scoped input and production guards.
                if server_name == "playwright":
                    from runtime.browser_input import call_browser_tool
                    result = await call_browser_tool(server, tool_name, args)
                    if getattr(result, "isError", False) and hasattr(result, "model_dump"):
                        guarded = result.model_dump()
                        if guarded.get("checkpoint_required"):
                            return json.dumps(guarded, ensure_ascii=False)
                else:
                    result = await server.session.call_tool(tool_name, arguments=args)'''
        if text.count(old)!=1:raise RuntimeError('Pinned MCP action dispatch changed. Refusing an unverified input adapter.')
        text=text.replace(old,new,1)
    # Run-code is for observation/download events. Input uses the bounded
    # adapter above, which sends genuine Playwright input directly under lock.
    old='(?:click|dispatchEvent|requestSubmit)'
    new='(?:click|dblclick|tap|dispatchEvent|requestSubmit|press|pressSequentially|fill|insertText|focus|bringToFront|check|uncheck|selectOption)'
    text=text.replace(old,new)
    marker='# Horror Studio: arbitrary run-code cannot bypass production input.'
    if marker not in text:
        old='        # Horror Studio: do not bypass browser actionability with synthetic clicks.'
        new='''        # Horror Studio: arbitrary run-code cannot bypass production input.
        if server_name == "playwright" and tool_name in ("browser_run_code", "browser_run_code_unsafe"):
            return json.dumps({"error": "Raw browser run-code is disabled in production. Use browser snapshots, read-only browser_evaluate, and exact-ref guarded input. The fixed internal button adapter remains available.", "input_not_attempted": True})

'''+old
        if text.count(old)!=1:raise RuntimeError('Pinned code-tool guard changed. Refusing an unverified raw-code restriction.')
        text=text.replace(old,new,1)
    path.write_text(text,encoding='utf-8')
    return {'application_errors_do_not_trip_transport_circuit':True,
            'explicit_snapshot_ref_normalization':True,
            'browser_reference_validation':True,
            'synthetic_click_guard':True,
            'timeout_recovery_routing':True,
            'browser_visibility_preflight':True,'background_element_input':True,'automatic_tab_activation':False,
            'browser_screenshot_multimodal':True,'page_scoped_button_input':True,'raw_generation_guard':True}
