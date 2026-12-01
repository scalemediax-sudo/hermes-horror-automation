"""One locked original-download transaction; never generates media or fabricates success."""
import asyncio
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid
from studio import core as c
from studio.handoff import editor_text_matches
from runtime import operation_store as store
from runtime.asset_evidence import registered_asset_ready
from runtime.download_delivery import capture, reconcile
from runtime import submission_queue as queue


def _import_original(path,key,file,proof):
    evidence=path.parent/'download-intents'/('proof-'+uuid.uuid4().hex+'.json')
    store.save(evidence,proof)
    python=Path(sys.executable)
    if python.name.casefold()=='pythonw.exe':python=python.with_name('python.exe')
    result=subprocess.run([str(python),str(c.ROOT/'studio.py'),'asset','--project',str(path),'--id',key,
        '--file',str(file),'--source-url','https://flow.google.com/project/'+proof['provider_project_id'],
        '--source-width',str(proof['dimensions'][0]),'--source-height',str(proof['dimensions'][1]),
        '--evidence',str(evidence)],cwd=c.ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace',
        env={**os.environ,'PYTHONIOENCODING':'utf-8'},timeout=45)
    if result.returncode:raise ValueError('Existing original-asset importer rejected this evidence; queue was not completed.')


async def download_asset(project,key,port,*,refresh=False,download_directory=None,poll_seconds=1,polls=10):
    result={'state':'blocked','asset_id':key,'generation_requests':0}
    phase='project_validation'
    try:
        from runtime.run_lifecycle import require_active
        path,plan,state=c.project(project);require_active(path)
        with store.lock(path.parent):
            c.approved(plan,state)
            compiled=c.read(path.parent/'visual-prompts.json');packet=compiled['images'][key]
            c.need(compiled.get('plan_sha256')==c.plan_hash(plan),'Compiled plan changed.')
            ledger_file=store.queue_file(path.parent,store.active_revision(path.parent));ledger=c.read(ledger_file)
            job=ledger['jobs'][key]
            ready=registered_asset_ready(path,key,plan,state,compiled)
            dependencies={ref:state['assets'][ref]['sha256'] for ref in packet.get('references',[])}
            c.need(job.get('plan_sha256')==c.plan_hash(plan) and job.get('prompt_sha256')==c.plan_hash(packet)
                and job.get('dependencies')==dependencies,'Accepted job inputs changed.')
            if ready:
                proof=state['assets'][key]['provenance']
                c.need(job.get('status') in ('accepted','complete') and job.get('receipt')==proof.get('submission_receipt')
                    and (not job.get('provider_media_id') or job['provider_media_id']==proof.get('provider_media_id')),
                    'Verified file belongs to another queue job.')
            if ready and not refresh:
                if job.get('status')=='accepted':
                    queue._run_unlocked('complete',path,asset=key,revision=store.active_revision(path.parent));store.checkpoint(path.parent)
                return {**result,'state':'complete','cached':True}
            c.need(job.get('status')=='accepted' or (refresh and ready and job.get('status')=='complete'),
                   'A current accepted job is required; a complete queue row without a verified original is not success.')
            if not (refresh and ready):
                schedule=queue._run_unlocked('next',path,revision=store.active_revision(path.parent))
                if not schedule.get('collection_allowed'):
                    return {**result,'state':'waiting','code':'image_wave_not_ready_for_collection',
                            'phase':schedule['phase'],'next_action':'advance_queue',
                            'blocker':'Submit every eligible prompt in this wave at least five seconds apart and observe all outputs before downloading. Respect actual capacity; do not duplicate unknown jobs.'}
            context=c.read(path.parent/'browser-context.json')
            media=job.get('provider_media_id') or job.get('receipt')
            c.need(re.fullmatch(r'[A-Za-z0-9_-]{1,200}',str(media or '')),'Accepted media identity missing.')
            request={'project_id':context['project_id'],'media_id':media,'prompt':packet['prompt']}
            intent_file=path.parent/'download-intents'/('active-'+key+'.json')
            intent=c.read(intent_file) if intent_file.exists() else None
            binding={**request,'prompt_sha256':job['prompt_sha256'],'dependencies':dependencies,'receipt':job['receipt']}
            if intent and intent.get('binding')!=binding:
                c.need(intent.get('stage')=='complete','Reconcile the earlier download intent before changing inputs.')
                intent=None
            if intent and intent.get('stage')=='complete':intent=None
            if intent is None:
                phase='selected_output_inspection'
                observed=await port.original_inspect(request)
                if observed.get('status') in ('wrong_project','wrong_media','media_not_unique','history_prompt_mismatch','image_not_loaded'):
                    from runtime.original_browser import OriginalBrowserError
                    raise OriginalBrowserError(observed['status'])
                c.need(observed.get('origin') in ('https://flow.google.com','https://flow.google') and
                    observed.get('project_id')==request['project_id'] and observed.get('media_id')==media
                    and editor_text_matches(packet['prompt'],observed.get('prompt')),'Selected output, project or History prompt does not match the accepted job.')
                dimensions=observed.get('dimensions')
                c.need(isinstance(dimensions,list) and len(dimensions)==2 and all(type(n) is int and n>0 for n in dimensions),'Original image dimensions unavailable.')
                directory=Path(download_directory or os.environ.get('HERMES_FLOW_DOWNLOAD_DIR') or Path.home()/'Downloads')
                intent={'stage':'activated','binding':binding,'dimensions':dimensions,'baseline':capture(directory),
                        'event_destination':str((path.parent/'download-intents'/('original-'+uuid.uuid4().hex+'.png')).resolve())}
                store.save(intent_file,intent)  # Ambiguous RPCs must reconcile this same intent.
                phase='original_download_activation'
                try:
                    delivery=await port.original_download({**request,'destination':intent['event_destination']})
                except (Exception,asyncio.CancelledError):delivery={}
                if delivery.get('event_file')==intent['event_destination']:
                    intent['event_file']=delivery['event_file']
                intent['click_reported']=delivery.get('clicked') is True
                store.save(intent_file,intent)
            candidate=None;basis='directory-reconciliation'
            phase='original_delivery_reconciliation'
            for _ in range(max(1,polls)):
                # Fresh context is required even when the file event was lost.
                observed=await port.original_inspect(request)
                c.need(observed.get('origin') in ('https://flow.google.com','https://flow.google') and
                       observed.get('project_id')==request['project_id'] and observed.get('media_id')==media and
                       editor_text_matches(packet['prompt'],observed.get('prompt')),'Selected output changed during download.')
                if intent.get('event_file'):
                    file=Path(intent['event_file'])
                    if file.is_file():
                        c.need(not file.is_symlink() and file.resolve().is_relative_to(path.parent.resolve()),'Event destination is not a project-owned original file.')
                        from PIL import Image
                        with Image.open(file) as image:image.verify()
                        with Image.open(file) as image:image.load();dimensions=list(image.size)
                        c.need(dimensions==intent['dimensions'],'Event file has wrong dimensions.')
                        candidate={'file':str(file),'sha256':c.digest(file),'dimensions':dimensions};basis='browser-event';break
                delivery=reconcile(intent['baseline'],intent['dimensions'])
                if delivery['status']=='candidate_found':
                    item=delivery['candidates'][0]
                    # Combined with pre-click baseline, selected History/media and context;
                    # filename alone is never accepted as provider provenance.
                    if re.search(r'[_-]'+re.escape(media[:8])+r'(?: \(\d+\))?\.(?:png|jpe?g|webp)$',Path(item['file']).name,re.I):
                        candidate=item;break
                if poll_seconds:await asyncio.sleep(poll_seconds)
            if candidate is None:
                return {**result,'state':'needs_observation','code':'original_delivery_unconfirmed',
                        'blocker':'Original not uniquely delivered. Intent preserved; no second download click or completion edit is allowed.'}
            proof={'asset_id':key,'file_sha256':candidate['sha256'],'dimensions':candidate['dimensions'],
                'download':{'method':'browser-original','confirmed':True},'provider_project_id':request['project_id'],
                'provider_media_id':media,'submission_receipt':job['receipt'],
                'prompt_sha256':job['prompt_sha256'],'dependencies':dependencies}
            intent.update(stage='delivered',candidate=candidate,delivery_basis=basis);store.save(intent_file,intent)
            # Bind only the identity observed by the routine, never model-provided evidence.
            job['provider_media_id']=media;store.save(ledger_file,ledger)
            if job['status']=='accepted':
                phase='original_asset_registration'
                _import_original(path,key,Path(candidate['file']),proof)
                c.need(registered_asset_ready(path,key,plan,c.read(path.parent/'state.json'),compiled),'Original importer did not produce a verified registration.')
                queue._run_unlocked('complete',path,asset=key,revision=store.active_revision(path.parent))
            else:
                c.need(candidate['sha256']==state['assets'][key]['sha256'],'Refreshed original differs from the registered file; reconcile before replacement.')
            intent['stage']='complete';store.save(intent_file,intent);store.checkpoint(path.parent)
            return {**result,'state':'complete','delivery_basis':basis,'media_id':media,'file_sha256':candidate['sha256'],
                    'dimensions':candidate['dimensions'],'intent':str(intent_file)}
    except (Exception,asyncio.CancelledError):
        error=sys.exception()
        from runtime.original_browser import OriginalBrowserError
        detail=error.code if isinstance(error,OriginalBrowserError) else None
        return {**result,'code':'original_download_blocked','phase':phase,'browser_code':detail,
                'blocker':'Original download precondition or import failed. Preserve intent and queue; inspect saved evidence. No success or retry is assumed.'}
