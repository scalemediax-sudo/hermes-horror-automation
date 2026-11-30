"""Reproduce focus stealing at the MCP boundary without touching the live browser."""
import asyncio
import json
from types import SimpleNamespace as NS
import unittest
from runtime import browser_visibility as visibility
from runtime.browser_operations import execute_operation
from runtime.mcp_controller_bridge import ExistingPort
from verification.adaptive.test_review_regressions import ChangedPort
from verification.adaptive.test_browser_operations import request


class Session:
    def __init__(self,visible=False,focused=False):self.calls=[];self.visible=visible;self.focused=focused
    async def call_tool(self,name,arguments):
        self.calls.append((name,arguments))
        if name=='browser_tabs':value='- 0: (current) Flow (https://flow.google.com/project/p1)'
        elif name=='browser_evaluate':value=json.dumps({'horrorStudioVisibility':True,'visibilityState':'visible' if self.visible else 'hidden','hasFocus':self.focused})
        else:value='{}'
        return NS(isError=False,content=[NS(text=value)])


class BackgroundInput(unittest.IsolatedAsyncioTestCase):
    async def test_foreground_check_never_selects_or_raises_tab(self):
        session=Session(True,True)
        self.assertIsNone(await visibility.ensure_visible(session))
        self.assertFalse(any(n=='browser_tabs' and a.get('action')=='select' for n,a in session.calls))

    async def test_element_input_does_not_probe_or_steal_focus(self):
        session=Session()
        server=NS(session=session,_rpc_lock=asyncio.Lock(),_tools=[NS(name='browser_type', inputSchema={
            'type':'object','properties':{'target':{'type':'string'},'text':{'type':'string'},'submit':{'type':'boolean'}},
            'required':['target','text']})])
        port=ExistingPort(NS(_servers={'playwright':server}))
        await port.call('browser_type',{'ref':'e12','text':'demo','submit':False})
        self.assertEqual([('browser_type',{'target':'e12','text':'demo','submit':False})],session.calls)

    async def test_background_page_can_submit_to_bound_project(self):
        port=ChangedPort(change={'always':True,'visible':False,'focused':False})
        result=await execute_operation(port,request())
        self.assertEqual('confirmed',result['status'])
        self.assertFalse(any(n=='browser_mouse_click_xy' for n,a in port.inputs))

    async def test_background_wrong_project_still_gets_no_input(self):
        port=ChangedPort(change={'always':True,'visible':False,'focused':False,'project_id':'wrong'})
        self.assertEqual('blocked',(await execute_operation(port,request()))['status'])
        self.assertEqual([],port.inputs)

    async def test_background_no_input_does_not_trigger_mouse_recovery(self):
        port=ChangedPort(timeout=True,accepted=False,no_input=True,change={'always':True,'visible':False,'focused':False})
        self.assertEqual('blocked',(await execute_operation(port,request()))['status'])
        self.assertFalse(any(n=='browser_mouse_click_xy' for n,a in port.inputs))

    async def test_coordinate_input_requires_focus_without_raising_window(self):
        session=Session()
        port=ExistingPort(NS(_servers={'playwright':NS(session=session,_rpc_lock=asyncio.Lock())}))
        result=await port.call('browser_mouse_click_xy',{'x':50,'y':40})
        self.assertTrue(result['input_not_attempted'])
        self.assertFalse(any(n=='browser_mouse_click_xy' or (n=='browser_tabs' and a.get('action')=='select') for n,a in session.calls))
