import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from studio import core as c
from runtime.browser_operations import execute_operation
from runtime import flow_controller as controller
from runtime.flow_operations import marked_result
from runtime.asset_evidence import verify_asset
from verification.adaptive.test_browser_operations import FlowPort, request
from verification.adaptive import test_flow_controller as controller_fixtures
from verification.adaptive.test_asset_evidence import png


class ChangedPort(FlowPort):
    def __init__(self,**kwargs):
        self.change=kwargs.pop('change',{});self.screenshot_error=kwargs.pop('screenshot_error',False)
        super().__init__(**kwargs)
    async def call(self,name,args):
        if name=='browser_take_screenshot' and self.screenshot_error:return {'isError':True,'content':[]}
        value=await super().call(name,args)
        if name=='browser_evaluate' and 'horrorHitTest' not in args['function']:
            observation=marked_result(value,'horrorFlowObservation')
            observation.setdefault('origin','https://flow.google.com')
            observation.setdefault('selected_media_id','m1')
            if any(n=='browser_click' for n,a in self.inputs) or self.change.get('always'):
                observation.update({k:v for k,v in self.change.items() if k!='always'})
            return {'content':[{'type':'text','text':json.dumps(observation)}]}
        return value


class BrowserRegressions(unittest.IsolatedAsyncioTestCase):
    async def test_non_flow_origin_never_receives_prompt(self):
        port=ChangedPort(change={'always':True,'origin':'https://unrelated.example'})
        self.assertEqual('blocked',(await execute_operation(port,request()))['status'])
        self.assertEqual([],port.inputs)

    async def test_unrelated_new_media_card_does_not_confirm_generation(self):
        port=ChangedPort(change={'jobs':[{'id':'old-media','kind':'media','status':'ready','prompt':'another prompt'}]})
        self.assertEqual('unknown',(await execute_operation(port,request()))['status'])

    async def test_changed_composer_never_gets_fallback(self):
        for change in ({'project_id':'other'},{'prompt':'different'}, {'attachments':[{'id':'other','label':'wrong'}]}):
            port=ChangedPort(timeout=True,accepted=False,no_input=True,change=change)
            self.assertEqual('blocked',(await execute_operation(port,request()))['status'])
            self.assertFalse(any(n=='browser_mouse_click_xy' for n,a in port.inputs))

    async def test_failed_screenshot_prevents_coordinate_click(self):
        port=ChangedPort(timeout=True,accepted=False,no_input=True,screenshot_error=True)
        self.assertEqual('blocked',(await execute_operation(port,request()))['status'])
        self.assertFalse(any(n=='browser_mouse_click_xy' for n,a in port.inputs))

    async def test_proven_no_input_with_lost_focus_releases_attempt(self):
        port=ChangedPort(timeout=True,accepted=False,no_input=True,change={'focused':False})
        self.assertEqual('blocked',(await execute_operation(port,request()))['status'])

    async def test_download_confirmation_requires_selected_media_and_file_event(self):
        with tempfile.TemporaryDirectory() as temp:
            file=Path(temp)/'original.png';file.write_bytes(png())
            class DownloadPort(ChangedPort):
                async def call(self,name,args):
                    if name=='browser_snapshot':return {'content':[{'type':'text','text':'- button "Download original" [ref=e3]'}]}
                    if name=='browser_click':return {'content':[{'type':'text','text':f'### Events\n- Downloaded file original.png to "{file}"'}]}
                    return await super().call(name,args)
            port=DownloadPort(change={'always':True,'selected_media_id':'m1','controls':[{'label':'Download original','enabled':True,'visible':True,'unobstructed':True,'rect':[50,50,30,30]}]})
            result=await execute_operation(port,{'operation':'download_original','project_id':'p1','media_id':'m1'})
            self.assertEqual('confirmed',result['status']);self.assertEqual(c.digest(file),result['evidence']['sha256'])


class ControllerRegressions(unittest.IsolatedAsyncioTestCase):
    setUp=controller_fixtures.Controller.setUp
    async def test_failed_asset_cannot_report_complete(self):
        c.save(self.path.parent/'submission-queue.json',{'jobs':{'CHAR-01-MEERA':{'status':'failed'}},'last_submit':0})
        result=await controller.advance(str(self.path),FlowPort(),now=100)
        self.assertNotEqual('complete',result['state'])

    async def test_active_revision_controls_status_and_checkpoint(self):
        c.save(self.path.parent/'submission-queue.json',{'jobs':{'CHAR-01-MEERA':{'status':'failed'}},'last_submit':0})
        c.save(self.path.parent/'browser-context.json',{'project_id':'p1','revision':2})
        result=await controller.advance(str(self.path),FlowPort(),now=100)
        self.assertEqual('progress',result['state'])
        self.assertEqual(2,c.read(self.path.parent/'checkpoint.json')['revision'])
        self.assertEqual('accepted',c.read(self.path.parent/'submission-queue-2.json')['jobs']['CHAR-01-MEERA']['status'])

    async def test_explicit_rejected_job_is_not_waited_forever(self):
        port=FlowPort();await controller.advance(str(self.path),port,now=100)
        port.jobs=[{'id':'job-1','kind':'job','status':'failed'}]
        result=await controller.advance(str(self.path),port,now=110)
        self.assertEqual('progress',result['state'])
        self.assertEqual('failed',c.read(self.path.parent/'submission-queue.json')['jobs']['CHAR-01-MEERA']['status'])

    async def test_unknown_provider_status_needs_inspection(self):
        port=FlowPort();await controller.advance(str(self.path),port,now=100)
        port.jobs=[{'id':'job-1','kind':'job','status':'observed'}]
        self.assertEqual('needs_observation',(await controller.advance(str(self.path),port,now=110))['state'])

    async def test_operation_events_survive_unknown_submission(self):
        await controller.advance(str(self.path),FlowPort(timeout=True,accepted=False),now=100)
        file=self.path.parent/'operation-events.json'
        self.assertTrue(file.exists());self.assertEqual('unknown',c.read(file)['events'][-1]['status'])

    async def test_standalone_queue_follows_active_revision(self):
        from runtime.submission_queue import run
        c.save(self.path.parent/'submission-queue.json',{'jobs':{'CHAR-01-MEERA':{'status':'failed'}},'last_submit':0})
        c.save(self.path.parent/'browser-context.json',{'project_id':'p1','revision':2})
        await controller.advance(str(self.path),FlowPort(),now=100)
        self.assertEqual(['CHAR-01-MEERA'],run('status',str(self.path),now=110)['pending'])

    async def test_helper_create_binds_observed_project_once(self):
        (self.path.parent/'browser-context.json').unlink()
        class CreationPort(ChangedPort):
            async def call(self,name,args):
                if name=='browser_snapshot':return {'content':[{'type':'text','text':'- button "New project" [ref=e4]'}]}
                result=await super().call(name,args)
                if name=='browser_evaluate' and 'horrorHitTest' not in args['function']:
                    value=marked_result(result,'horrorFlowObservation')
                    value.update(project_id='new-project' if self.inputs else None,
                        controls=[{'label':'New project','enabled':True,'visible':True,'unobstructed':True,'rect':[10,10,50,30]}])
                    return {'content':[{'type':'text','text':json.dumps(value)}]}
                return result
        port=CreationPort()
        self.assertEqual('progress',(await controller.operate(str(self.path),{'operation':'create_project'},port))['state'])
        self.assertEqual('new-project',c.read(self.path.parent/'browser-context.json')['project_id'])
        self.assertEqual('blocked',(await controller.operate(str(self.path),{'operation':'create_project'},port))['state'])
        self.assertEqual(1,sum(n=='browser_click' for n,a in port.inputs))

    async def test_collection_polls_later_jobs_fairly(self):
        from runtime.visual_prompts import compile_plan
        from verification.adaptive.fixtures import review
        p=c.read(self.path);p['characters'].append({'id':'CHAR-02-HAND','name':'hand','reference_prompt':'One isolated hand.'})
        state={};c.accept_plan(p,state,'option-a');c.save(self.path,p);c.save(self.path.parent/'state.json',state)
        c.save(self.path.parent/'semantic-review.json',review(p));compile_plan(self.path)
        compiled=c.read(self.path.parent/'visual-prompts.json')
        jobs={key:{'status':'accepted','receipt':receipt,'plan_sha256':c.plan_hash(p),'dependencies':{},'prompt_sha256':c.plan_hash(compiled['images'][key])}
              for key,receipt in [('CHAR-01-MEERA','j1'),('CHAR-02-HAND','j2')]}
        c.save(self.path.parent/'submission-queue.json',{'jobs':jobs,'last_submit':0})
        port=FlowPort(accepted=False);port.jobs=[{'id':'j1','kind':'job','status':'pending'},{'id':'j2','kind':'job','status':'completed','media_id':'m2'}]
        self.assertEqual('waiting',(await controller.advance(str(self.path),port,now=110))['state'])
        result=await controller.advance(str(self.path),port,now=120)
        self.assertEqual('CHAR-02-HAND',result['evidence']['asset'])


class ReviewShape(unittest.TestCase):
    def test_scalar_review_row_returns_pending(self):
        from verification.adaptive.fixtures import plan,review
        from runtime.plan_checks import check_plan
        p=plan();r=review(p);r['scenes'].append('stray model output')
        self.assertFalse(check_plan(p,r)['ready'])


class IdentityRegression(unittest.TestCase):
    def test_import_must_match_bound_project_and_submission(self):
        with tempfile.TemporaryDirectory() as temp:
            file=Path(temp)/'file.png';file.write_bytes(png())
            expected={'asset_id':'CHAR-01-MEERA','prompt_sha256':'a'*64,'dependencies':{},'provider_project_id':'p1','submission_receipt':'job1','provider_media_id':'m1'}
            observed={'provider_project_id':'p2','submission_receipt':'job2','provider_media_id':'m2','prompt_sha256':'a'*64,'dependencies':{},'dimensions':[1,1],
                'download':{'method':'browser-original','confirmed':True},'inspection':{'sha256':c.digest(file),'asset_id':'CHAR-01-MEERA','identity_match':True,'prompt_match':True,'original_not_screenshot':True,'observation':'Red pixel.'}}
            self.assertFalse(verify_asset(file,expected,observed)['ready'])

    def test_helper_routines_exposed_to_agent(self):
        from runtime.mcp_controller_bridge import register
        registry=controller_fixtures.Registry()
        for name in ('snapshot','click','type','evaluate','take_screenshot','mouse_click_xy','tabs'):
            registry.tools['mcp_playwright_browser_'+name]={'toolset':'mcp-playwright'}
        mcp=type('MCP',(),{'_servers':{'playwright':type('Server',(),{'session':object()})()}})
        with patch('runtime.mcp_controller_bridge.dependencies',return_value=(registry,mcp)):
            register(Path('.'))
        self.assertIn('horror_browser_operation',registry.tools)
