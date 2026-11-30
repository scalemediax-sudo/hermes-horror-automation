"""The adapter must reject unsafe substitutions and never retry uncertain input."""
import asyncio
import json
import subprocess
import unittest
from types import SimpleNamespace as NS

from runtime import browser_input as subject


def tool(name, properties, required=()):
    return NS(name=name, inputSchema={'type':'object','properties':properties,'required':list(required)})


def result(value):
    return NS(isError=False, content=[NS(type='text', text=value)])


class Session:
    def __init__(self, response=None):
        self.calls=[]
        self.response=response or result('### Result\n'+json.dumps({'horrorButtonInput':True,'status':'activated'}))

    async def call_tool(self, name, arguments):
        self.calls.append((name, arguments))
        if name=='browser_snapshot':
            return result('### Page\n- Page URL: https://labs.google/fx/tools/flow/project/123\n### Snapshot\n- button "Create" [ref=f2e8]')
        if isinstance(self.response, Exception): raise self.response
        return self.response


def server(response=None):
    return NS(session=Session(response), _tools=[
        tool('browser_click', {'target':{'type':'string'},'button':{'type':'string'},'doubleClick':{'type':'boolean'},'modifiers':{'type':'array'},'element':{'type':'string'}}, ['target']),
        tool('browser_type', {'target':{'type':'string'},'text':{'type':'string'}}, ['target','text']),
        tool('browser_snapshot', {}),
        tool('browser_run_code_unsafe', {'code':{'type':'string'},'filename':{'type':'string'}}),
    ])


class BrowserInputAdapter(unittest.TestCase):
    def test_raw_flow_enter_and_pointer_cannot_bypass_reserved_button(self):
        for name,args in [('browser_press_key',{'key':'Enter'}),('browser_mouse_click_xy',{'x':5,'y':5})]:
            with self.subTest(name=name):
                srv=server()
                output=asyncio.run(subject.call_browser_tool(srv,name,args))
                self.assertTrue(output.isError)
                self.assertNotIn(name,[n for n,a in srv.session.calls])
    def test_schema_rename_preserves_exact_frame_ref_without_mutating_input(self):
        args={'ref':'f2e8','text':'x'}
        self.assertEqual(subject.normalize_browser_arguments(server(),'browser_type',args), {'target':'f2e8','text':'x'})
        self.assertEqual(args, {'ref':'f2e8','text':'x'})

    def test_rejects_ambiguous_or_injected_ref_and_unknown_schema(self):
        for args in ({'ref':'e8','target':'e9'},{'ref':'e8 >> button'},{'ref':'e8;process.exit()'}):
            with self.assertRaises(ValueError): subject.normalize_browser_arguments(server(),'browser_click',args)
        with self.assertRaises(ValueError): subject.normalize_browser_arguments(NS(_tools=[]),'browser_click',{'ref':'e8'})

    def test_legacy_schema_keeps_ref(self):
        legacy=NS(_tools=[tool('browser_click',{'ref':{'type':'string'}},['ref'])])
        self.assertEqual(subject.normalize_browser_arguments(legacy,'browser_click',{'target':'f2e8'}), {'ref':'f2e8'})

    def test_required_fields_and_types_follow_discovered_schema(self):
        for args in ({'ref':'e8'},{'ref':'e8','text':42}):
            with self.assertRaises(ValueError): subject.normalize_browser_arguments(server(),'browser_type',args)

    def test_known_flow_origins_and_paths_only(self):
        for url in ('https://flow.google.com/project/p1','https://flow.google/project/p1/edit/a1',
                    'https://flow.google.com/','https://labs.google/fx/en/tools/flow/project/p1'):
            self.assertTrue(subject._flow_url(url),url)
        for url in ('https://flow.google.com/other','https://evil.test/project/p1',
                    'https://flow.google.com.evil.test/project/p1','https://labs.google/other'):
            with self.assertRaises(ValueError):subject.button_activation_code('e8',url)

    def test_primary_button_activation_never_calls_click(self):
        srv=server()
        output=asyncio.run(subject.call_browser_tool(srv,'browser_click',{'ref':'f2e8'},guard_submission=False))
        self.assertFalse(output.isError)
        self.assertEqual([name for name,args in srv.session.calls], ['browser_snapshot','browser_run_code_unsafe'])

    def test_controller_bridge_uses_same_schema_and_page_adapter(self):
        from runtime.mcp_controller_bridge import ExistingPort
        srv=server()
        srv._rpc_lock=asyncio.Lock()
        asyncio.run(ExistingPort(NS(_servers={'playwright':srv})).call('browser_click',{'ref':'f2e8'}))
        self.assertEqual([name for name,args in srv.session.calls], ['browser_snapshot','browser_run_code_unsafe'])

    def test_unknown_activation_never_falls_through_to_click(self):
        for response in (RuntimeError('connection lost'), NS(isError=True,content=[]),result('no marker')):
            srv=server(response)
            output=asyncio.run(subject.call_browser_tool(srv,'browser_click',{'ref':'f2e8'},guard_submission=False))
            self.assertTrue(output.isError)
            value=json.loads(output.content[0].text)
            self.assertTrue(value['checkpoint_required'])
            self.assertFalse(value['input_not_attempted'])
            self.assertNotIn('browser_click',[name for name,args in srv.session.calls])

    def test_blocker_result_preserves_error_metadata_through_bridge(self):
        value=subject.input_error_result({'error':'stop','input_not_attempted':True,'checkpoint_required':True})
        self.assertEqual(value.model_dump()['content'][0]['text'],json.dumps({'error':'stop','input_not_attempted':True,'checkpoint_required':True}))

    def test_nonbutton_preflight_can_use_original_pointer_click(self):
        srv=server(result(json.dumps({'horrorButtonInput':True,'status':'not_button'})))
        asyncio.run(subject.call_browser_tool(srv,'browser_click',{'ref':'f2e8'},guard_submission=False))
        self.assertEqual(srv.session.calls[-1], ('browser_click',{'target':'f2e8'}))

    def test_modified_pointer_click_keeps_requested_semantics(self):
        srv=server()
        asyncio.run(subject.call_browser_tool(srv,'browser_click',{'ref':'e8','button':'right'},guard_submission=False))
        self.assertEqual(srv.session.calls, [('browser_click',{'target':'e8','button':'right'})])

    def test_generated_code_executes_safety_gates_and_one_enter(self):
        self._exercise_code('https://labs.google/fx/tools/flow/project/123')

    def test_url_data_is_not_reinterpreted_as_a_template_placeholder(self):
        self._exercise_code('https://labs.google/fx/tools/flow/project/123?q=EXACT_REF')

    def _exercise_code(self,url):
        code=subject.button_activation_code('f2e8',url)
        harness=r'''
const code = JSON.parse(process.argv[1]);
const expected = JSON.parse(process.argv[2]);
const run = eval('('+code+')');
(async () => {
const results=[];
for (const mode of ['ok','wrong_url','duplicate','disabled','hidden','div','wrong_frame','modal','inert']) {
  const presses=[];
  const locator={count:async()=>mode==='duplicate'?2:1,
    isVisible:async()=>mode!=='hidden', isEnabled:async()=>mode!=='disabled',
    evaluate:async(fn)=>{
      const element={tagName:mode==='div'?'DIV':'BUTTON', disabled:mode==='disabled',
        ownerDocument:{location:{href:mode==='wrong_frame'?'https://evil.test/':expected},
          querySelectorAll:()=>mode==='modal'?[{getBoundingClientRect:()=>({width:10,height:10}),contains:()=>false}]:[]},
        closest:()=>mode==='inert'?{}:null,getAttribute:()=>null};
      return fn(element);
    },
    press:async(key,options)=>presses.push({key,options})};
  const page={url:()=>mode==='wrong_url'?'https://evil.test/':expected,
    getByRef:ref=>{if(ref!=='f2e8')throw Error('wrong ref');return locator;}};
  const value=await run(page); results.push({mode,value,presses});
}
process.stdout.write(JSON.stringify(results));
})().catch(e=>{console.error(e);process.exit(1)});
'''
        output=subprocess.run(['node','-e',harness,json.dumps(code),json.dumps(url)],capture_output=True,text=True,check=True)
        rows={row['mode']:row for row in json.loads(output.stdout)}
        for mode in ('ok',):
            self.assertEqual(rows[mode]['presses'],[{'key':'Enter','options':{'timeout':3000}}])
            self.assertEqual(rows[mode]['value']['status'],'activated')
        for mode in ('wrong_url','duplicate','disabled','hidden','div','wrong_frame','modal','inert'):
            self.assertEqual(rows[mode]['presses'],[],mode)


if __name__=='__main__': unittest.main()
