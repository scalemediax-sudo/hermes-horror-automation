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
