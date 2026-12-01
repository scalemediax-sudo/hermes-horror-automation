"""Background Windows entrypoint: pywin32 hooks, TLS and real MCP discovery."""
import os
from pathlib import Path
import runpy
import site
import sys
import json

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
venv=Path(os.environ['VIRTUAL_ENV'])
site.addsitedir(str(venv/'Lib/site-packages'))
home=Path(os.environ['HERMES_HOME']);log=home/'logs/gateway-stdio.log';log.parent.mkdir(parents=True,exist_ok=True)
if sys.stdout is None:sys.stdout=open(log,'a',encoding='utf-8',buffering=1)
if sys.stderr is None:sys.stderr=sys.stdout
from runtime.manage import profile_env
profile_env()
from runtime.patches import apply
apply(root/'.local/runtime/hermes-agent')
from runtime.gallery_patch import apply as patch_gallery
from runtime.workflow_integrity import apply as patch_workflow
patch_gallery(root/'.local/runtime/hermes-agent')
patch_workflow(root/'.local/runtime/hermes-agent')
from runtime.production_tools import apply as patch_production_tools
patch_production_tools(root/'.local/runtime/hermes-agent')
from runtime.run_lifecycle import apply as patch_lifecycle
patch_lifecycle(root/'.local/runtime/hermes-agent')
from tools.mcp_tool import _MCP_AVAILABLE, discover_mcp_tools
if not _MCP_AVAILABLE:raise RuntimeError('MCP dependencies did not load; repair pywin32/venv initialization.')
names=discover_mcp_tools()
required={'mcp_playwright_browser_snapshot','mcp_playwright_browser_click','mcp_playwright_browser_type',
          'mcp_playwright_browser_mouse_click_xy','mcp_playwright_browser_tabs','mcp_playwright_browser_evaluate'}
if not required <= set(names):raise RuntimeError('Playwright MCP did not register its browser tools. Repair onboarding; do not start a browser-less bot.')
from runtime.mcp_controller_bridge import register
controller=register(root)
from runtime.asset_evidence import instruction_status
instructions=instruction_status(root/'skills/horror-studio/SKILL.md',home/'skills/horror-studio/SKILL.md')
(home/'runtime-health.json').write_text(json.dumps({'pid':os.getpid(),'mcp_tools':len(names),'required_browser_tools':True,
    'registered_recovery_tools':sorted(n for n in names if n in required or n=='mcp_playwright_browser_take_screenshot'),
    'timeout_recovery_routing':True,'browser_visibility_preflight':True,'tls_verification':True,
    'adaptive_controller':controller,'instructions':instructions,'background_element_input':True,
    'automatic_tab_activation':False,'foreground_pointer_guard':True,'browser_screenshot_multimodal':True,
    'page_scoped_button_input':True,'telegram_scene_multiselect':True,'repository_skill_guard':True,'raw_generation_guard':True,
    'fresh_generation_routing':True,'production_record_guard':True},indent=2)+'\n')
sys.argv=['hermes','gateway','run']
runpy.run_module('hermes_cli.main',run_name='__main__')
