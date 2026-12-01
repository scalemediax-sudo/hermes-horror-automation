"""Fixed, narrow Playwright routines for original images; model code is never accepted."""
import json
import re


class OriginalBrowserError(ValueError):
    def __init__(self,code):
        self.code=code
        super().__init__(code)


def original_code(request,*,download=False):
    for key in ('project_id','media_id'):
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,200}',str(request.get(key,''))):raise ValueError('Opaque provider IDs required.')
    data={key:request[key] for key in ('project_id','media_id','prompt')}
    data.update(download=download,destination=request.get('destination'))
    return r'''async (page) => {
  const input = INPUT_DATA;
  const out = value => ({horrorOriginal:true,...value});
  const clean = s => String(s || '').replace(/[\t\n\r\f\v \u00a0]+/g,' ').trim();
  const context = () => {
    const url = new URL(page.url());
    return ['https://flow.google.com','https://flow.google'].includes(url.origin) &&
      url.pathname.split('/')[2] === input.project_id && url.pathname.startsWith('/project/');
  };
  // A fresh MCP connection may own a blank tab. Bind only that blank tab to
  // the explicitly requested saved project, never hijack an unrelated page.
  if (page.url() === 'about:blank') {
    await page.goto('https://flow.google.com/project/'+input.project_id,{waitUntil:'domcontentloaded',timeout:15000});
    await page.locator('img[data-media-id="'+input.media_id+'"]').waitFor({state:'visible',timeout:10000});
  }
  if (!context()) return out({status:'wrong_project'});
  let history = page.locator('img[alt="Tile displaying a user\'s image"][data-media-id]');
  const inEditor = () => new URL(page.url()).pathname.includes('/edit/');
  if (!input.download) {
    if (inEditor()) {
      if (await history.count() !== 1 || await history.getAttribute('data-media-id') !== input.media_id) {
        await page.getByRole('button',{name:'Finished editing',exact:true}).click({timeout:5000});
      }
    }
    if (!inEditor()) {
      const tile=page.locator('img[data-media-id="'+input.media_id+'"]');
      if (await tile.count() !== 1) return out({status:'media_not_unique'});
      await tile.dblclick({timeout:5000});
      await page.waitForURL('**/edit/**',{timeout:5000});
    }
  }
  if (!context() || !inEditor() || await history.count() !== 1 ||
      await history.getAttribute('data-media-id') !== input.media_id) return out({status:'wrong_media'});
  const prompts=await page.getByText(input.prompt,{exact:true}).allTextContents({timeout:3000});
  if (!prompts.length || !prompts.some(s => clean(s) === clean(input.prompt))) return out({status:'history_prompt_mismatch'});
  const image=page.getByRole('img',{name:'Read-only image view',exact:true});
  await image.waitFor({state:'visible',timeout:5000});
  const dimensions=await image.evaluate(e=>[e.naturalWidth,e.naturalHeight]);
  if (!dimensions.every(n=>Number.isInteger(n)&&n>0)) return out({status:'image_not_loaded'});
  const metadata={origin:new URL(page.url()).origin,project_id:input.project_id,
    media_id:input.media_id,prompt:input.prompt,dimensions};
  if (!input.download) return out(metadata);
  await page.getByRole('button',{name:'Download media',exact:true}).click({timeout:5000});
  const original=page.getByText('1K Original size',{exact:true});
  if (await original.count() !== 1 || !await original.isVisible() || !await original.isEnabled())
    return out({status:'original_control_unavailable'});
  // Start listening before the one ordinary original-download click.
  const event=page.waitForEvent('download',{timeout:10000}).then(async d=>{
    await d.saveAs(input.destination); return input.destination;
  }).catch(()=>null);
  await original.click({timeout:5000});
  const event_file=await event;
  return out({...metadata,clicked:true,event_file});
}'''.replace('INPUT_DATA',json.dumps(data,ensure_ascii=False))


async def run_original(mcp,request,*,download=False):
    from runtime.flow_operations import marked_result, text_result
    server=mcp._servers.get('playwright')
    if not server or not server.session:raise OriginalBrowserError('selected_browser_session_unavailable')
    names={getattr(t,'name',None) if not isinstance(t,dict) else t.get('name') for t in server._tools}
    if 'browser_run_code_unsafe' not in names:raise OriginalBrowserError('fixed_browser_routine_capability_unavailable')
    async with server._rpc_lock:
        result=await server.session.call_tool('browser_run_code_unsafe',arguments={'code':original_code(request,download=download)})
    result=result.model_dump() if hasattr(result,'model_dump') else result
    try:return marked_result(result,'horrorOriginal')
    except ValueError:
        text=text_result(result)
        # Only enumerated technical signals escape the browser result. Never
        # serialize its raw payload, account details or signed image URLs.
        missing=re.search(r'([A-Za-z][A-Za-z0-9_.]*(?:\([^\n]{0,40}\))?) is not a function',text)
        if missing:raise OriginalBrowserError('browser_method_unavailable:'+re.sub(r'\([^)]*\)','()',missing[1])) from None
        if 'Timeout' in text:raise OriginalBrowserError('browser_original_timeout') from None
        if 'No page' in text or 'No tab' in text:raise OriginalBrowserError('browser_page_unavailable') from None
        if 'Unsupported' in text:raise OriginalBrowserError('browser_routine_unsupported') from None
        raise OriginalBrowserError('browser_original_result_missing') from None
