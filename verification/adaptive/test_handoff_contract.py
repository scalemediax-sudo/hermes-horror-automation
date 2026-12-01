import asyncio
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from studio import core as c
from runtime import flow_controller as controller
from runtime.submission_queue import run
from runtime.visual_prompts import compile_plan
from verification.adaptive.fixtures import plan,review
from runtime import flow_operations as flow
from runtime.browser_operations import execute_operation
from verification.adaptive.test_browser_operations import FlowPort,request
from types import SimpleNamespace as NS
import json


class ProjectHandoff(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.path=self.root/'projects/story/plan.json';self.path.parent.mkdir(parents=True)
        for name,value in [('ROOT',self.root),('PROJECTS',self.root/'projects'),('LOCAL',self.root/'.local')]:
            guard=patch.object(c,name,value);guard.start();self.addCleanup(guard.stop)
        self.plan=plan();state={};c.accept_plan(self.plan,state,'option-a')
        c.save(self.path,self.plan);c.save(self.path.with_name('state.json'),state)
        c.save(self.path.with_name('semantic-review.json'),review(self.plan));compile_plan(self.path)

    def aliases(self):
        return ['story','story/plan.json','projects/story','projects/story/plan.json',str(self.path.parent),str(self.path)]

    def test_public_project_entry_points_agree_on_all_supported_aliases(self):
        for alias in self.aliases():
            with self.subTest(alias=alias):
                try:resolved=controller.location(alias)[0]
                except ValueError:resolved=None
                self.assertEqual(self.path,resolved)
                self.assertEqual(self.path,c.project(alias)[0])
                self.assertEqual('CHAR-01-MEERA',run('next',alias,now=100)['work_packet']['asset'])
                self.assertTrue(compile_plan(alias)['compiled'])

    def test_missing_project_has_specific_safe_error(self):
        result=asyncio.run(controller.advance('missing-story',None))
        self.assertEqual('project_plan_missing',result.get('code'))
        self.assertIn('existing project',result['blocker'])
        self.assertNotIn(str(self.root),result['blocker'])

    def test_helper_resolution_errors_are_structured_too(self):
        try:result=asyncio.run(controller.operate('missing-story',{'operation':'create_project'},None))
        except ValueError:result={}
        self.assertEqual('project_plan_missing',result.get('code'))

    def test_workspace_boundary_is_preserved(self):
        outside=self.root/'outside/plan.json';c.save(outside,self.plan)
        for supplied in [str(outside),'../../outside/plan.json']:
            with self.subTest(supplied=supplied),self.assertRaises(ValueError) as error:c.project(supplied)
            self.assertEqual('project_outside_workspace',getattr(error.exception,'code',None))

    def test_bare_alias_does_not_bypass_inactive_run_fence(self):
        c.save(c.LOCAL/'run-control.json',{'status':'awaiting_intake','id':'fresh'})
        with self.assertRaisesRegex(ValueError,'fresh|paused'):controller.location(str(self.path))
        with self.assertRaisesRegex(ValueError,'fresh|paused'):controller.location('story')

    def test_inactive_alias_cannot_recompile(self):
        c.save(c.LOCAL/'run-control.json',{'status':'awaiting_intake','id':'fresh'})
        compiled=self.path.with_name('visual-prompts.json');before=compiled.read_bytes()
        with self.assertRaisesRegex(ValueError,'fresh|paused'):compile_plan('story')
        self.assertEqual(before,compiled.read_bytes())

    def test_inactive_alias_cannot_send_project_notifications(self):
        from runtime.notifications import notify
        from unittest.mock import Mock
        c.save(c.LOCAL/'run-control.json',{'status':'awaiting_intake','id':'fresh'})
        api=Mock();api.call.return_value={'message_id':1}
        with patch('runtime.notifications.credentials',return_value={'TELEGRAM_ALLOWED_USERS':'42','TELEGRAM_BOT_TOKEN':'fixture'}),patch('runtime.notifications.Telegram',return_value=api):
            with self.assertRaisesRegex(ValueError,'fresh|paused'):
                notify('error',project='story',message='Old run error',fix='Select active project')
        api.call.assert_not_called()

    @unittest.skipUnless(__import__('os').name=='nt','Windows filesystem path casing')
    def test_windows_path_case_aliases_share_the_same_plan(self):
        for alias in ['PROJECTS\\story','projects\\story\\PLAN.JSON',str(self.path).upper()]:
            with self.subTest(alias=alias):self.assertEqual(self.path,c.project(alias)[0])

    def test_resolved_symlink_target_must_still_be_named_plan(self):
        other=self.path.with_name('other.json');c.save(other,self.plan)
        from studio.handoff import resolve_project_path
        original=Path.resolve
        def linklike(path,*args,**kwargs):
            return other if path==self.path else original(path,*args,**kwargs)
        # Windows may deny creating symlinks. Model its Path.resolve boundary,
        # retaining a real on-disk target and real containment/file checks.
        with patch.object(Path,'resolve',linklike),self.assertRaises(ValueError) as error:
            resolve_project_path(self.path,root=self.root,projects=self.root/'projects')
        self.assertEqual('project_outside_workspace',getattr(error.exception,'code',None))

    def test_dot_project_selection_has_a_typed_precondition_error(self):
        try:result=asyncio.run(controller.advance('.',None))
        except IndexError:result={}
        self.assertEqual('project_required',result.get('code'))

    def test_raw_gate_accepts_rendered_spacing_without_changing_source_packet(self):
        from runtime.production_guard import before_submission
        compiled=self.path.with_name('visual-prompts.json');original=compiled.read_bytes()
        text=c.read(compiled)['images']['CHAR-01-MEERA']['prompt']
        c.save(self.path.with_name('browser-context.json'),{'project_id':'p1'})
        run('reserve','story',asset='CHAR-01-MEERA',now=100)
        async def call_tool(name,arguments):
            return NS(isError=False,content=[NS(text=json.dumps({'horrorFlowObservation':True,'origin':'https://flow.google.com',
                'project_id':'p1','prompt':text.replace('\n','\n\n\n\n\n'),'attachments':[]}))])
        result=asyncio.run(before_submission(NS(session=NS(call_tool=call_tool)),
            '- Page URL: https://flow.google.com/project/p1\n- button "Start generation" [ref=e8]','e8',now=100))
        self.assertIsNone(result)
        self.assertEqual(original,compiled.read_bytes())


class EditorHandoff(unittest.TestCase):
    expected='STYLE\nCHARACTER REFERENCE: रोहन\nOne subject. No scene action.'

    def context(self,text):
        return {'origin':'https://flow.google.com','project_id':'p1','prompt':text,'attachments':[]}

    def test_paragraph_breaks_nbsp_crlf_and_tabs_are_presentation_only(self):
        for actual in [self.expected.replace('\n','\n'*5),self.expected.replace('\n','\r\n\r\n'),
                       self.expected.replace(' ','\u00a0'),self.expected.replace(' ','\t')]:
            with self.subTest(actual=repr(actual)):
                self.assertTrue(flow.intended_context(self.context(actual),request(prompt=self.expected)))

    def test_wording_punctuation_case_order_and_hindi_remain_locked(self):
        for actual in [None,'',self.expected.replace('No scene action.','Scene action.'),
                       self.expected.replace('रोहन','मोहन'),self.expected.replace('रोहन','रो हन'),
                       self.expected.replace('No','no'),self.expected.replace('subject.','subject!')]:
            with self.subTest(actual=actual):
                self.assertFalse(flow.intended_context(self.context(actual),request(prompt=self.expected)))

    def test_rendered_job_text_uses_same_rule_but_digest_remains_exact(self):
        job={'kind':'job','prompt':self.expected.replace('\n','\n'*5)}
        self.assertTrue(flow.correlated_job(job,request(prompt=self.expected,prompt_sha256='locked-packet')))
        job['prompt_sha256']='other-packet'
        self.assertFalse(flow.correlated_job(job,request(prompt=self.expected,prompt_sha256='locked-packet')))

    def test_already_matching_editor_is_not_cleared_and_refilled(self):
        port=FlowPort();port.text=self.expected.replace('\n','\n'*5)
        before=port.text
        output=asyncio.run(execute_operation(port,request(prompt=self.expected)))
        self.assertEqual('confirmed',output['status'])
        self.assertEqual([],[(n,a) for n,a in port.inputs if n=='browser_type'])
        self.assertEqual(before,port.text)

    def test_editor_reformatting_after_one_fill_is_verified_without_retry(self):
        class Reformats(FlowPort):
            async def call(self,name,arguments):
                output=await super().call(name,arguments)
                if name=='browser_type':self.text=self.text.replace('\n','\n'*5)
                return output
        port=Reformats();output=asyncio.run(execute_operation(port,request(prompt=self.expected)))
        self.assertEqual('confirmed',output['status'])
        self.assertEqual(1,sum(n=='browser_type' for n,a in port.inputs))
        self.assertEqual(1,sum(n=='browser_click' for n,a in port.inputs))

    def test_failed_editor_readback_has_a_specific_safe_code(self):
        class ChangesWording(FlowPort):
            async def call(self,name,arguments):
                output=await super().call(name,arguments)
                if name=='browser_type':self.text='changed actual wording'
                return output
        port=ChangesWording();output=asyncio.run(execute_operation(port,request(prompt=self.expected)))
        self.assertEqual('prompt_changed',output.get('code'))
        self.assertEqual('blocked',output['status'])
        self.assertFalse(any(n=='browser_click' for n,a in port.inputs))
