"""Register one composite tool without creating another browser or MCP transport."""
import asyncio
import json
from pathlib import Path
from runtime.browser_visibility import INPUT_TOOLS, ensure_visible

REQUIRED={'snapshot','click','type','evaluate','take_screenshot','mouse_click_xy','tabs'}


def dependencies():
    from tools.registry import registry
    from tools import mcp_tool
    return registry,mcp_tool


class ExistingPort:
    def __init__(self,mcp): self.mcp=mcp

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
            if name in INPUT_TOOLS:
                issue=await ensure_visible(server.session)
                if issue: return {**issue,'input_not_attempted':True}
            result=await server.session.call_tool(name,arguments=arguments)
            return result.model_dump() if hasattr(result,'model_dump') else result


def register(source_root: Path) -> dict:
    registry,mcp=dependencies()
    missing=[name for name in sorted(REQUIRED) if not registry.get_toolset_for_tool('mcp_playwright_browser_'+name)]
    if mcp is None or missing or not getattr(mcp,'_servers',{}).get('playwright'):
        return {'available':False,'missing_browser_tools':missing,'reason':'Existing selected-profile MCP connection required.'}
    if registry.get_toolset_for_tool('horror_flow_advance'):
        return {'available':True,'registered':False}

    def handler(args,**kwargs):
        from runtime.flow_controller import advance
        try:
            result=mcp._run_on_mcp_loop(lambda:advance(args['project'],ExistingPort(mcp)),timeout=120)
        except (Exception,asyncio.CancelledError):
            result={'schema':'adaptive.v1','state':'needs_observation','blocker':'Controller interrupted; reconcile saved reservations before another submission.'}
        return json.dumps(result,ensure_ascii=False)

    registry.register(name='horror_flow_advance',toolset='mcp-playwright',schema={
        'name':'horror_flow_advance','description':'Advance approved Flow image jobs using the existing browser; reconcile uncertain submissions before retries.',
        'parameters':{'type':'object','properties':{'project':{'type':'string'}},'required':['project'],'additionalProperties':False}},
        handler=handler,is_async=False)
    return {'available':True,'registered':True}
