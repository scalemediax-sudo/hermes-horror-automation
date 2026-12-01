import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from runtime.original_browser import original_code
from runtime.production_tools import apply


class OriginalBrowser(unittest.TestCase):
    def test_fixed_routine_compiles_and_never_generates_or_extracts_credentials(self):
        code=original_code({'project_id':'p1','media_id':'m1','prompt':"Hindi ' quote \n INPUT_DATA",'destination':'C:/Downloads/file.png'},download=True)
        result=subprocess.run(['node','-e','new Function("return (" + '+json.dumps(code)+' + ")");'],capture_output=True,text=True)
        self.assertEqual(0,result.returncode,result.stderr)
        for forbidden in ['Start generation','document.cookie','fetch(','toDataURL','force:true','bringToFront']:
            self.assertNotIn(forbidden,code)
        self.assertLess(code.index("page.waitForEvent('download'"),code.index('await original.click'))

    def test_only_blank_page_may_navigate_to_the_explicit_bound_project(self):
        code=original_code({'project_id':'p1','media_id':'m1','prompt':'locked'})
        self.assertIn("if (page.url() === 'about:blank')",code)
        self.assertIn("await page.goto('https://flow.google.com/project/'+input.project_id",code)
        self.assertLess(code.index("if (page.url() === 'about:blank')"),code.index("if (!context())"))

    @unittest.skipUnless(os.environ.get('HERMES_MCP_SOURCE'),'Pinned runtime required')
    def test_pinned_dispatcher_guard_is_idempotent_and_after_bridge_unwrap(self):
        source=Path(os.environ['HERMES_MCP_SOURCE']).parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);file=folder/'model_tools.py';file.write_bytes((source/'model_tools.py').read_bytes())
            apply(folder);before=file.read_bytes();apply(folder);self.assertEqual(before,file.read_bytes())
            text=file.read_text(encoding='utf-8');self.assertLess(text.index('_scoped_deferrable ='),text.index('protected_result = protect_production_tool'))
            compile(text,str(file),'exec')
