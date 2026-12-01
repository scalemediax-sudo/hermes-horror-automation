import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from runtime.production_tools import intercept
from studio import core as c


class ProductionTools(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.projects=self.root/'projects';self.projects.mkdir()
        for name,value in [('ROOT',self.root),('PROJECTS',self.projects)]:
            m=patch.object(c,name,value);m.start();self.addCleanup(m.stop)

    def test_protected_records_and_source_cannot_be_patched(self):
        for name in ['projects/story/state.json','projects/story/submission-queue.json','runtime/file.py','.local/config.json']:
            result=intercept('patch',{'path':str(self.root/name),'old_string':'x','new_string':'y'})
            self.assertIn('error',json.loads(result))

    def test_inline_code_shell_and_manual_asset_import_are_rejected(self):
        for command in ['python -c "print(1)"','python studio.py status; echo bad',
            'python studio.py asset --id x','python studio.py status && echo done',
            'python runtime/submission_queue.py complete --project projects/story/plan.json',
            'powershell Remove-Item state.json']:
            self.assertIn('error',json.loads(intercept('terminal',{'command':command})))

    def test_safe_status_is_executed_without_a_shell(self):
        from types import SimpleNamespace
        with patch('runtime.production_tools.subprocess.run',return_value=SimpleNamespace(returncode=0,stdout='OK',stderr='')) as run:
            result=json.loads(intercept('terminal',{'command':'python studio.py status --project projects/story/plan.json'}))
        self.assertEqual('OK',result['output']);self.assertIs(False,run.call_args.kwargs.get('shell',False))

    def test_unapproved_plan_may_be_written_but_approved_plan_cannot(self):
        folder=self.projects/'story';folder.mkdir()
        self.assertIsNone(intercept('write_file',{'path':str(folder/'plan.json'),'content':'{}'}))
        (folder/'state.json').write_text(json.dumps({'script_approval':{'source':'option-a'}}))
        self.assertIn('error',json.loads(intercept('write_file',{'path':str(folder/'plan.json'),'content':'{}'})))

    def test_alternate_code_execution_is_blocked(self):
        for name in ['execute_code','process','delegate_task','spawn_agent','python']:
            self.assertIn('error',json.loads(intercept(name,{})))

    def test_patch_payload_cannot_contain_extra_protected_file_edits(self):
        folder=self.projects/'story';folder.mkdir()
        result=intercept('patch',{'path':str(folder/'plan.json'),'patch':'*** Update File: state.json\n+bad'})
        self.assertIn('error',json.loads(result))

    def test_browser_download_tool_and_reads_remain_available(self):
        self.assertIsNone(intercept('horror_download_asset',{'project':'story','asset_id':'CHAR-01'}))
        self.assertIsNone(intercept('read_file',{'path':str(self.root/'docs/production.md')}))
