"""Execute the actual pinned patched handler against an offline MCP boundary."""
import ast
import asyncio
import json
import os
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace as NS
import unittest

from runtime.patches import apply


def load_handler(session, tools):
    # A disposable source copy ensures this never writes the installed runtime.
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory)
        (root/'tools').mkdir()
        path=root/'tools/mcp_tool.py'
        path.write_bytes(Path(os.environ['HERMES_MCP_SOURCE']).read_bytes())
        apply(root)
        tree=ast.parse(path.read_text(encoding='utf-8'))
    handler=next(node for node in tree.body
                 if isinstance(node,ast.FunctionDef) and node.name=='_make_tool_handler')
    namespace=dict(json=json,time=time,_lock=threading.Lock(),
        _servers={'playwright':NS(session=session,_tools=tools,_rpc_lock=asyncio.Lock())},
        _server_error_counts={},_server_breaker_opened_at={},_CIRCUIT_BREAKER_THRESHOLD=3,
        _CIRCUIT_BREAKER_COOLDOWN_SEC=60,_run_on_mcp_loop=lambda fn,timeout:asyncio.run(fn()),
        _reset_server_error=lambda name:None,_cache_mcp_image_block=lambda block:'',List=list)
    exec(compile(ast.Module(body=[handler],type_ignores=[]),'<pinned-input-handler>','exec'),namespace)
    return namespace['_make_tool_handler']


def discovered_tools():
    # Mirror the discovered pinned dialect, including optional submit and code.
    return [NS(name=name,inputSchema={'type':'object','properties':props,'required':required})
            for name,props,required in (
                ('browser_type',{'target':{'type':'string'},'text':{'type':'string'},
                                 'submit':{'type':'boolean'}},['target','text']),
                ('browser_click',{'target':{'type':'string'}},['target']),
                ('browser_snapshot',{},[]),
                ('browser_run_code_unsafe',{'code':{'type':'string'},'filename':{'type':'string'}},[]))]


class OfflineSession:
    def __init__(self): self.calls=[]

    async def call_tool(self,name,arguments):
        self.calls.append((name,arguments))
        if name=='browser_type':
            return NS(isError=False,content=[NS(type='text',text='Filled field')])
        if name=='browser_snapshot':
            return NS(isError=False,content=[NS(type='text',text=
                '### Page\n- Page URL: https://flow.google.com/project/offline-fixture\n'
                '### Snapshot\n- button "New project" [ref=f6e244]')])
        if name=='browser_run_code_unsafe':
            # A server error after dispatch provides no proof Enter was unsent.
            return NS(isError=True,content=[NS(type='text',text='Connection lost after input')])
        raise AssertionError('Unexpected browser call: '+name)


@unittest.skipUnless(os.environ.get('HERMES_MCP_SOURCE'),
                     'Set HERMES_MCP_SOURCE to the pinned mcp_tool.py for offline handler integration.')
class RawInputIntegration(unittest.TestCase):
    def test_raw_code_cannot_send_keyboard_input_around_the_adapter(self):
        session=OfflineSession()
        handler=load_handler(session,discovered_tools())('playwright','browser_run_code_unsafe',10)
        for code in ["async (page) => { await page.keyboard.press('Enter'); }",
                     "async (page) => { await page.bringToFront(); }",
                     "async (page) => { await page.keyboard.down('Enter'); await page.keyboard.up('Enter'); }",
                     "async (page) => { await page.mouse.down(); await page.mouse.up(); }",
                     "async (page) => page.title()"]:
            output=json.loads(handler({'code':code}))
            self.assertIn('disabled',output['error'])
        self.assertEqual([],session.calls)
    def test_raw_type_normalizes_both_aliases_from_discovered_schema(self):
        session=OfflineSession()
        handler=load_handler(session,discovered_tools())('playwright','browser_type',10)
        for field in ('ref','target'):
            with self.subTest(field=field):
                args={field:'f6e244','text':'fixture prompt','submit':False}
                original=dict(args)
                output=json.loads(handler(args))
                self.assertEqual(output,{'result':'Filled field'})
                self.assertEqual(session.calls[-1],('browser_type',{
                    'target':'f6e244','text':'fixture prompt','submit':False}))
                self.assertEqual(args,original)
        self.assertEqual(len(session.calls),2)

    def test_uncertain_input_checkpoint_survives_raw_handler_unchanged(self):
        session=OfflineSession()
        handler=load_handler(session,discovered_tools())('playwright','browser_click',10)
        output=json.loads(handler({'ref':'f6e244'}))
        self.assertTrue(output['checkpoint_required'])
        self.assertTrue(output['stop_recovery'])
        self.assertFalse(output['input_not_attempted'])
        self.assertEqual(output['code'],'page_input_uncertain')
        self.assertTrue(output['isError'])
        # The original adapter payload, rather than a generic recovery error
        # string, must retain exactly the same metadata through the raw wrapper.
        payload=json.loads(output['content'][0]['text'])
        self.assertEqual({key:output[key] for key in payload},payload)
        self.assertEqual([name for name,args in session.calls],
                         ['browser_snapshot','browser_run_code_unsafe'])

    def test_raw_type_submit_is_blocked_before_any_browser_input(self):
        session=OfflineSession()
        handler=load_handler(session,discovered_tools())('playwright','browser_type',10)
        output=json.loads(handler({'ref':'f6e244','text':'fixture prompt','submit':True}))
        self.assertTrue(output['input_not_attempted'])
        self.assertIn('error',output)
        self.assertEqual(session.calls,[])
