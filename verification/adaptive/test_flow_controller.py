import asyncio
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from studio import core as c
from runtime.visual_prompts import compile_plan
from runtime.flow_controller import advance, reconcile, operate
from runtime.operation_store import lock, Busy
from runtime.mcp_controller_bridge import register
from verification.adaptive.fixtures import plan, review
from verification.adaptive.test_browser_operations import FlowPort


class Controller(unittest.IsolatedAsyncioTestCase):
    async def test_bind_existing_requires_matching_live_project_and_no_other_owner(self):
        (self.path.parent/'browser-context.json').unlink()
        result=await operate(str(self.path),{'operation':'bind_project','project_id':'p1'},FlowPort())
        self.assertEqual('progress',result['state'])
        self.assertEqual('p1',c.read(self.path.parent/'browser-context.json')['project_id'])
        result=await operate(str(self.path),{'operation':'bind_project','project_id':'another'},FlowPort())
        self.assertEqual('blocked',result['state'])
    async def test_failed_wave_without_inflight_work_is_blocked_not_polled_forever(self):
        blocked={'unverified_assets':[],'stale_references':[],'unconfirmed':[],'phase':'blocked',
                 'in_flight':[],'work_packet':None,'pending':[],'eligible':['CHAR-02-OTHER']}
        with patch('runtime.flow_controller.queue._run_unlocked',return_value=blocked):
            result=await advance(str(self.path),FlowPort(),now=100)
        self.assertEqual('blocked',result['state'])
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.patch = patch.object(c, 'PROJECTS', self.root); self.patch.start(); self.addCleanup(self.patch.stop)
        self.path = self.root/'story'/'plan.json'; self.path.parent.mkdir()
        p = plan(); state = {}; c.accept_plan(p, state, 'option-a')
        c.save(self.path, p); c.save(self.path.parent/'state.json', state)
        c.save(self.path.parent/'semantic-review.json', review(p)); compile_plan(self.path)
        c.save(self.path.parent/'browser-context.json', {'project_id': 'p1'})

    async def test_acceptance_dispatches_without_completion_wait(self):
        port = FlowPort()
        result = await advance(str(self.path), port, now=100)
        self.assertEqual('progress', result['state'])
        ledger = c.read(self.path.parent/'submission-queue.json')
        self.assertEqual('accepted', ledger['jobs']['CHAR-01-MEERA']['status'])
        self.assertEqual('job-1', ledger['jobs']['CHAR-01-MEERA']['receipt'])
        self.assertEqual('accepted', c.read(self.path.parent/'checkpoint.json')['jobs']['CHAR-01-MEERA']['status'])

    async def test_unknown_submission_survives_restart_without_duplicate(self):
        port = FlowPort(timeout=True, accepted=False)
        self.assertEqual('needs_observation', (await advance(str(self.path), port, now=100))['state'])
        result = await advance(str(self.path), port, now=110)
        self.assertEqual('needs_observation', result['state'])
        self.assertEqual(1, sum(n == 'browser_click' for n,a in port.inputs))

    async def test_reconcile_requires_unique_new_receipt(self):
        port = FlowPort(timeout=True, accepted=False)
        await advance(str(self.path), port, now=100)
        prompt=c.read(self.path.parent/'visual-prompts.json')['images']['CHAR-01-MEERA']['prompt']
        result = reconcile(str(self.path), {'origin':'https://flow.google.com','project_id': 'p1', 'jobs': [{'id': 'new-job', 'kind':'job','prompt':prompt, 'status': 'pending'}]})
        self.assertEqual('progress', result['state'])
        self.assertEqual('new-job', c.read(self.path.parent/'submission-queue.json')['jobs']['CHAR-01-MEERA']['receipt'])

    async def test_overlapping_calls_cannot_reserve_twice(self):
        with lock(self.path.parent):
            self.assertEqual('blocked', (await advance(str(self.path), FlowPort(), now=100))['state'])

    async def test_dependency_wave_defers_scene_and_five_second_spacing(self):
        p = c.read(self.path)
        p['characters'].append({'id': 'CHAR-02-HAND', 'name': 'hand', 'reference_prompt': 'One hand.'})
        state = {}; c.accept_plan(p, state, 'option-a'); c.save(self.path,p); c.save(self.path.parent/'state.json',state)
        c.save(self.path.parent/'semantic-review.json',review(p)); compile_plan(self.path)
        port = FlowPort()
        await advance(str(self.path), port, now=100)
        self.assertEqual('waiting', (await advance(str(self.path), port, now=102))['state'])
        port.jobs = [{'id': 'job-1', 'status': 'pending'}]
        # A second accepted receipt is required; identical IDs cannot be reused.
        port.accepted = False
        result = await advance(str(self.path), port, now=106)
        self.assertEqual('needs_observation', result['state'])
        jobs = c.read(self.path.parent/'submission-queue.json')['jobs']
        self.assertIn('CHAR-02-HAND', jobs); self.assertNotIn('opening-001', jobs)

    async def test_missing_semantic_review_blocks_all_browser_calls(self):
        (self.path.parent/'semantic-review.json').unlink()
        port = FlowPort()
        self.assertEqual('blocked', (await advance(str(self.path),port))['state']); self.assertEqual([],port.calls)


class Registry:
    def __init__(self): self.tools = {}
    def get_toolset_for_tool(self, name): return self.tools.get(name,{}).get('toolset')
    def register(self, **kwargs): self.tools[kwargs['name']] = kwargs


class Bridge(unittest.TestCase):
    def test_register_idempotent_and_missing_tools_fail_closed(self):
        registry = Registry()
        with patch('runtime.mcp_controller_bridge.dependencies', return_value=(registry,None)):
            self.assertFalse(register(Path('.'))['available'])
        self.assertEqual({},registry.tools)

    def test_register_handler_dispatches_to_existing_transport(self):
        registry = Registry()
        class MCP:
            _servers = {'playwright': type('Server',(),{'session': object()})()}
            @staticmethod
            def _run_on_mcp_loop(factory, timeout): return asyncio.run(factory())
        for name in ('snapshot','click','type','evaluate','take_screenshot','mouse_click_xy','tabs'):
            registry.tools['mcp_playwright_browser_'+name] = {'toolset':'mcp-playwright'}
        async def fake_advance(project, port, now=None):
            return {'state':'progress','project':project}
        with patch('runtime.mcp_controller_bridge.dependencies',return_value=(registry,MCP)), patch('runtime.flow_controller.advance',fake_advance):
            self.assertTrue(register(Path('.'))['available']); register(Path('.'))
            result = json.loads(registry.tools['horror_flow_advance']['handler']({'project':'projects/a/plan.json'}))
        self.assertEqual('progress',result['state'])
        self.assertEqual(10,len(registry.tools))
        self.assertIn('horror_download_asset',registry.tools)
