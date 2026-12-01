"""Keep raw Flow Generate clicks inside the same compiled dependency queue."""
import json
import re
import time
from urllib.parse import urlparse
from studio import core as c
from runtime import operation_store as store
from runtime.asset_evidence import registered_asset_ready
from runtime.flow_operations import OBSERVE, refs
from studio.handoff import editor_text_matches,HandoffError


def _text(result):
    return '\n'.join(getattr(x,'text','') or '' for x in getattr(result,'content',[]) or [])


def _observation(result):
    if getattr(result,'isError',False):raise ValueError('Composer observation failed')
    text=_text(result);decoder=json.JSONDecoder()
    found=[]
    for i,ch in enumerate(text):
        if ch!='{':continue
        try:value,_=decoder.raw_decode(text[i:])
        except ValueError:continue
        if isinstance(value,dict) and value.get('horrorFlowObservation') is True:found.append(value)
    c.need(len(found)==1,'Composer observation is unavailable')
    return found[0]


def _project(project_id):
    matches=[]
    for file in c.PROJECTS.glob('*/plan.json'):
        context=file.with_name('browser-context.json'); checkpoint=file.with_name('checkpoint.json')
        try:
            bound=c.read(context).get('project_id') if context.exists() else None
            url=c.read(checkpoint).get('provider_project_urls',{}).get('flow','') if checkpoint.exists() else ''
            if bound==project_id or re.search(r'/project/'+re.escape(project_id)+r'(?:/|$)',url):matches.append(file)
        except (ValueError,OSError):continue
    c.need(len(matches)==1,'Bind the current Flow project to exactly one local plan before generation')
    return matches[0]


async def before_submission(server,snapshot,ref,now=None):
    if not any(button['ref']==ref and button['label'] in ('Start generation','Generate')
               for button in refs(snapshot,'button')):return None
    try:
        urls=re.findall(r'^- Page URL: (\S+)\s*$',snapshot,re.M)
        c.need(len(urls)==1,'Current Flow URL is unknown')
        parsed=urlparse(urls[0]);match=re.search(r'/project/([A-Za-z0-9_-]+)(?:/|$)',parsed.path)
        c.need(parsed.hostname in ('flow.google.com','flow.google','labs.google') and match,'Current Flow project is unknown')
        project_id=match[1];path=_project(project_id)
        with store.lock(path.parent):
            from runtime.run_lifecycle import require_active
            require_active(path)
            path,plan,state=c.project(path);c.approved(plan,state)
            compiled=c.read(path.with_name('visual-prompts.json'))
            c.need(compiled.get('plan_sha256')==c.plan_hash(plan),'Recompile the locked plan before generation')
            observation=_observation(await server.session.call_tool('browser_evaluate',arguments={'function':OBSERVE}))
            c.need(observation.get('project_id')==project_id and observation.get('origin')==parsed.scheme+'://'+parsed.netloc,'Composer project changed')
            prompt=observation.get('prompt')
            if prompt is None:raise HandoffError('prompt_not_observed')
            matches=[key for key,packet in compiled['images'].items() if editor_text_matches(packet['prompt'],prompt)]
            if not matches:raise HandoffError('prompt_changed')
            revision=store.active_revision(path.parent);ledger=c.read(store.queue_file(path.parent,revision))
            reserved=[key for key in matches if ledger.get('jobs',{}).get(key,{}).get('status')=='submitting']
            c.need(len(reserved)==1,'Reserve exactly one eligible work packet before Generate; reconcile unknown submissions')
            key=reserved[0];job=ledger['jobs'][key]
            c.need(job.get('status')=='submitting' and job.get('prompt_sha256')==c.plan_hash(compiled['images'][key]),'Reserve the eligible asset before Generate; reconcile any earlier unknown submission')
            c.need(not job.get('raw_activation_attempt'),'An input attempt already exists for this reservation; reconcile the provider job before any second activation')
            c.need(not any(k!=key and v.get('status')=='submitting' for k,v in ledger['jobs'].items()),'Reconcile earlier unknown submissions before Generate')
            stamp=time.time() if now is None else now
            c.need(stamp>=job.get('not_before',float('inf')),'Legacy/unspaced reservation needs reconciliation; do not submit blindly')
            references=compiled['images'][key].get('references',[])
            for asset in plan['characters']:
                if key.startswith('BG-') or references:
                    c.need(registered_asset_ready(path,asset['id'],plan,state,compiled),'Generate/register all original character references first')
            if references:
                for asset in plan['backgrounds']:
                    c.need(registered_asset_ready(path,asset['id'],plan,state,compiled),'Generate/register all original empty backgrounds before scenes')
                expected={dep:state.get('assets',{}).get(dep,{}).get('sha256') for dep in references}
                c.need(job.get('dependencies')==expected and 0<=stamp-job.get('attachment_verified_at',0)<=120,'Record fresh scene reference attachments before reserving')
                for dep in references:
                    item=state['assets'][dep]
                    c.need(registered_asset_ready(path,dep,plan,state,compiled),'Required original reference has not been verified')
                    c.need(job.get('references',{}).get(dep,{}).get('provider_asset_id')==item.get('provider_asset_id'),'Saved reference identity mismatch')
                    c.need(item['provenance']['provider_project_id']==project_id,'Reference belongs to another Flow project')
                actual={x['id'] for x in observation.get('attachments',[])}
                c.need(actual=={state['assets'][dep]['provider_asset_id'] for dep in references},'Observed composer attachments are missing or differ from the reserved references; map the actual saved ingredient IDs before submission')
            else:
                c.need(not observation.get('attachments'),'Clear unexpected ingredients before generating a standalone reference or empty background')
            job['raw_activation_attempt']={'ref':ref,'at':stamp}
            store.save(store.queue_file(path.parent,revision),ledger)
        return None
    except (ValueError,KeyError,OSError,store.Busy) as error:
        return {'error':str(error),'code':error.code if isinstance(error,HandoffError) else 'production_precondition','input_not_attempted':True,
                'checkpoint_required':True,'stop_recovery':True,
                'next_step':'Use the current compiled queue work packet and original-download evidence. Preserve existing jobs/files; do not bypass this check with another input tool.'}


def release_unattempted(snapshot,ref):
    """Release only an adapter-confirmed preflight with no input; never a timeout."""
    urls=re.findall(r'^- Page URL: (\S+)\s*$',snapshot,re.M)
    if len(urls)!=1:return
    match=re.search(r'/project/([A-Za-z0-9_-]+)(?:/|$)',urlparse(urls[0]).path)
    if not match:return
    try:
        path=_project(match[1])
        with store.lock(path.parent):
            file=store.queue_file(path.parent,store.active_revision(path.parent));ledger=c.read(file)
            pending=[job for job in ledger.get('jobs',{}).values() if job.get('status')=='submitting' and job.get('raw_activation_attempt',{}).get('ref')==ref]
            if len(pending)==1:
                pending[0].pop('raw_activation_attempt',None);store.save(file,ledger)
    except (ValueError,KeyError,OSError,store.Busy):return
