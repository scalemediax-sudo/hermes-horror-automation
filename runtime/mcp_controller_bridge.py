"""Register one composite tool without creating another browser or MCP transport."""
import asyncio
import json
from pathlib import Path
from runtime.browser_visibility import ensure_input
from runtime.browser_input import call_browser_tool
from studio.handoff import HandoffError

REQUIRED={'snapshot','click','type','evaluate','take_screenshot','mouse_click_xy','tabs'}


def dependencies():
    from tools.registry import registry
    from tools import mcp_tool
    return registry,mcp_tool


class ExistingPort:
    def __init__(self,mcp): self.mcp=mcp

    async def original_inspect(self,request):
        from runtime.original_browser import run_original
        return await run_original(self.mcp,request)

    async def original_download(self,request):
        from runtime.original_browser import run_original
        return await run_original(self.mcp,request,download=True)

    async def call(self,name,arguments):
        server=self.mcp._servers.get('playwright')
        if not server or not server.session: raise RuntimeError('Selected Playwright session is unavailable.')
        if name not in {'browser_'+x for x in REQUIRED}: raise ValueError('Unsupported controller browser call.')
        # Only fixed, read-only observation/hit-test functions enter this adapter.
        if name=='browser_evaluate':
            from runtime.flow_operations import OBSERVE
            code=arguments.get('function','')
            if code!=OBSERVE and not ('horrorHitTest:true' in code and 'document.elementFromPoint' in code):
                raise ValueError('Unapproved browser evaluation.')
        async with server._rpc_lock:
            issue=await ensure_input(server.session,name,arguments)
            if issue: return {**issue,'input_not_attempted':True}
            # Controller owns its project reservation/lock and submission gate.
            result=await call_browser_tool(server,name,arguments,guard_submission=False)
            return result.model_dump() if hasattr(result,'model_dump') else result


def register(source_root: Path) -> dict:
    registry,mcp=dependencies()
    missing=[name for name in sorted(REQUIRED) if not registry.get_toolset_for_tool('mcp_playwright_browser_'+name)]
    if mcp is None or missing or not getattr(mcp,'_servers',{}).get('playwright'):
        return {'available':False,'missing_browser_tools':missing,'reason':'Existing selected-profile MCP connection required.'}
    already=bool(registry.get_toolset_for_tool('horror_flow_advance'))

    def handler(args,**kwargs):
        from runtime.flow_controller import advance
        try:
            result=mcp._run_on_mcp_loop(lambda:advance(args['project'],ExistingPort(mcp)),timeout=120)
        except HandoffError as error:
            result={'schema':'adaptive.v1','state':'blocked','code':error.code,'blocker':str(error)}
        except (Exception,asyncio.CancelledError):
            result={'schema':'adaptive.v1','state':'needs_observation','blocker':'Controller interrupted; reconcile saved reservations before another submission.'}
        return json.dumps(result,ensure_ascii=False)

    if not already:registry.register(name='horror_flow_advance',toolset='mcp-playwright',schema={
        'name':'horror_flow_advance','description':'Advance approved Flow image jobs using the existing browser. Project accepts a saved folder name, projects/NAME/plan.json or absolute project path. Reconcile uncertain submissions before retries.',
        'parameters':{'type':'object','properties':{'project':{'type':'string'}},'required':['project'],'additionalProperties':False}},
        handler=handler,is_async=False)
    def operation_handler(args,**kwargs):
        from runtime.flow_controller import operate
        try:
            result=mcp._run_on_mcp_loop(lambda:operate(args['project'],args['request'],ExistingPort(mcp)),timeout=120)
        except HandoffError as error:
            result={'schema':'adaptive.v1','state':'blocked','code':error.code,'blocker':str(error)}
        except (Exception,asyncio.CancelledError):
            result={'schema':'adaptive.v1','state':'needs_observation','blocker':'Helper interrupted; inspect the saved intent before another activation.'}
        return json.dumps(result,ensure_ascii=False)
    if not registry.get_toolset_for_tool('horror_browser_operation'):
        registry.register(name='horror_browser_operation',toolset='mcp-playwright',schema={
            'name':'horror_browser_operation','description':'Run a verified non-generation Flow helper in the existing browser: create project, select saved ingredient, inspect job or download selected original.',
            'parameters':{'type':'object','properties':{'project':{'type':'string'},'request':{'type':'object','properties':{
                'operation':{'type':'string','enum':['create_project','bind_project','select_ingredient','inspect_job','download_original']},
                'project_id':{'type':'string'},
                'asset_id':{'type':'string'},'ingredient_label':{'type':'string'},
                'mapping':{'type':'object','properties':{'label':{'type':'string'},'observation_id':{'type':'string'}},'required':['label','observation_id'],'additionalProperties':False}},
                'required':['operation'],'additionalProperties':False}},'required':['project','request'],'additionalProperties':False}},
            handler=operation_handler,is_async=False)
    def download_handler(args,**kwargs):
        from runtime.original_download import download_asset
        try:
            result=mcp._run_on_mcp_loop(lambda:download_asset(args['project'],args['asset_id'],ExistingPort(mcp),
                refresh=args.get('refresh',False)),timeout=120)
        except (Exception,asyncio.CancelledError):
            result={'state':'blocked','code':'original_download_interrupted','blocker':'Inspect the saved download intent; do not repeat a download or patch completion records.'}
        return json.dumps(result,ensure_ascii=False)
    if not registry.get_toolset_for_tool('horror_download_asset'):
        registry.register(name='horror_download_asset',toolset='mcp-playwright',schema={
            'name':'horror_download_asset','description':'Download and register one accepted Flow original, verify its exact media and History prompt, then complete its queue item. Generates no media. Refresh re-downloads a verified existing asset for an explicit check.',
            'parameters':{'type':'object','properties':{'project':{'type':'string'},'asset_id':{'type':'string'},
                'refresh':{'type':'boolean'}},'required':['project','asset_id'],'additionalProperties':False}},
            handler=download_handler,is_async=False)
    return {'available':True,'registered':not already,'original_download_tool':True}
