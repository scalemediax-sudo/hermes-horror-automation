"""Exercise the real pinned handler in isolation; no browser or provider calls."""
import ast
import asyncio
import base64
import json
import os
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace as NS
import unittest

from runtime.patches import apply
from runtime.browser_visibility import visibility_error
from runtime.browser_vision import screenshot_result

PNG = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII='


class VisionRecovery(unittest.TestCase):
    def test_screenshot_pixels_work_without_a_cached_file(self):
        result = screenshot_result(NS(content=[NS(type='image', mimeType='image/png', data=PNG)]))
        self.assertTrue(result['_multimodal'])
        self.assertEqual(2, len(result['content']))
        self.assertNotIn('MEDIA:', result['text_summary'])
        self.assertIn('visual input was not delivered', result['text_summary'])

    def test_invalid_or_oversized_image_does_not_enable_visual_guessing(self):
        for mime, data in [('text/html', PNG), ('image/png', '!invalid!'),
                           ('image/png', base64.b64encode(b'<html>not an image</html>').decode()),
                           ('image/png', base64.b64encode(b'\x89PNG\r\n\x1a\n').decode()),
                           ('image/png', 'A' * (12 * 1024 * 1024))]:
            with self.subTest(mime=mime, length=len(data)):
                result = json.loads(screenshot_result(NS(content=[NS(type='image', mimeType=mime, data=data)])))
                self.assertEqual('screenshot_unavailable', result['code'])
                self.assertTrue(result['input_not_attempted'])

    def test_hidden_fallback_is_a_checkpoint_not_another_retry(self):
        result = NS(isError=False, content=[NS(text=json.dumps({
            'horrorStudioVisibility': True, 'visibilityState': 'hidden', 'hasFocus': False}))])
        issue = visibility_error(result)
        self.assertEqual('foreground_required', issue.get('code'))
        self.assertTrue(issue.get('stop_recovery'))
        self.assertEqual('user_restored_window', issue.get('resume_when'))

    def test_unreadable_focus_evidence_also_stops_recovery(self):
        for result in [NS(isError=True, content=[]), NS(isError=False, content=[NS(text='No visibility marker')])]:
            with self.subTest(result=result):
                issue = visibility_error(result)
                self.assertTrue(issue.get('stop_recovery'))
                self.assertEqual('visibility_unconfirmed', issue.get('code'))

    @unittest.skipUnless(os.environ.get('HERMES_MCP_SOURCE'), 'Set HERMES_MCP_SOURCE to the pinned mcp_tool.py for integration verification.')
    def test_real_patched_handler_returns_pixels_without_media_send(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); (root/'tools').mkdir()
            source = Path(os.environ['HERMES_MCP_SOURCE']).read_bytes()
            file = root/'tools/mcp_tool.py'; file.write_bytes(source)
            apply(root); first = file.read_bytes(); apply(root)
            self.assertEqual(first, file.read_bytes())
            tree = ast.parse(first)
            handler = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == '_make_tool_handler')
            calls = []
            async def call_tool(name, arguments):
                calls.append(name)
                return NS(isError=False, structuredContent={'viewport': [1, 1]}, content=[
                    NS(text='Current Flow viewport'), NS(type='image', mimeType='image/png', data=PNG)])
            namespace = dict(json=json, time=time, _lock=threading.Lock(),
                _servers={'playwright': NS(session=NS(call_tool=call_tool), _rpc_lock=asyncio.Lock())},
                _server_error_counts={}, _server_breaker_opened_at={}, _CIRCUIT_BREAKER_THRESHOLD=3,
                _CIRCUIT_BREAKER_COOLDOWN_SEC=60, _run_on_mcp_loop=lambda fn, timeout: asyncio.run(fn()),
                _reset_server_error=lambda name: None,
                _cache_mcp_image_block=lambda block: 'MEDIA:private-screenshot.png' if hasattr(block, 'data') else '',
                List=list)
            exec(compile(ast.Module(body=[handler], type_ignores=[]), '<pinned-handler>', 'exec'), namespace)
            output = namespace['_make_tool_handler']('playwright', 'browser_take_screenshot', 10)({})
            self.assertIsInstance(output, dict, 'Screenshot must use Hermes multimodal envelope, not a MEDIA string.')
            self.assertTrue(output['_multimodal'])
            self.assertIn('Current Flow viewport', output['content'][0]['text'])
            self.assertIn('visual input was not delivered', output['content'][0]['text'])
            self.assertEqual(base64.b64decode(PNG), base64.b64decode(output['content'][1]['image_url']['url'].split(',')[1]))
            self.assertNotIn('MEDIA:', output['text_summary'])
            self.assertEqual([1, 1], output['meta']['structuredContent']['viewport'])
            self.assertIn('"viewport": [1, 1]', output['content'][0]['text'])
            self.assertEqual(['browser_take_screenshot'], calls)
            # Exercise the actual pinned provider-rejection stripping path.
            sanitizer = Path(os.environ['HERMES_MCP_SOURCE']).parents[1]/'agent/message_sanitization.py'
            stripper = next(n for n in ast.parse(sanitizer.read_text(encoding='utf-8')).body
                            if isinstance(n, ast.FunctionDef) and n.name == '_strip_images_from_messages')
            scope = {}
            exec(compile(ast.Module(body=[stripper], type_ignores=[]), '<pinned-sanitizer>', 'exec'), scope)
            messages = [{'role': 'tool', 'content': output['content'], 'tool_call_id': 'test'}]
            self.assertTrue(scope['_strip_images_from_messages'](messages))
            text = messages[0]['content'][0]['text']
            self.assertIn('visual input was not delivered', text)
            self.assertIn('"viewport": [1, 1]', text)
            self.assertEqual(1, len(messages[0]['content']))
            # Other tool responses retain their existing wire format.
            ordinary = namespace['_make_tool_handler']('playwright', 'browser_snapshot', 10)({})
            self.assertIsInstance(ordinary, str)
            self.assertIn('result', json.loads(ordinary))
