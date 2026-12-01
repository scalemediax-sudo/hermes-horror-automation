"""Advance an approved Flow queue through the existing browser connection."""
import asyncio
import re
import time
from pathlib import Path
from studio import core as c
from runtime import submission_queue as queue
from runtime import operation_store as store
from runtime.browser_operations import execute_operation
from runtime.flow_operations import observe, correlated_job
from runtime.plan_checks import check_plan
from studio.handoff import HandoffError


def outcome(state, evidence=None, blocker=None, wake=0):
    return {'schema':'adaptive.v1','state':state,'evidence':evidence or {},'blocker':blocker,'next_wake_seconds':wake}


def location(project):
    result=c.project(project)
    from runtime.run_lifecycle import require_active
    require_active(result[0])
    return result


def _reconcile(path, observations, now=None):
    context=c.read(path.parent/'browser-context.json')
    if observations.get('project_id') != context.get('project_id'):
        return outcome('blocked',blocker='Observation belongs to another project.')
    revision=context.get('revision',1)
    file=store.queue_file(path.parent,revision)
    ledger=c.read(file) if file.exists() else {'jobs':{}}
    uncertain=[(key,j) for key,j in ledger['jobs'].items() if j['status']=='submitting']
    if len(uncertain)!=1: return outcome('needs_observation',blocker='No unique unknown submission to reconcile.')
    key,job=uncertain[0]
    baseline=job.get('baseline_ids')
    if baseline is None: return outcome('needs_observation',blocker='Legacy reservation lacks a baseline; inspect original job identity manually.')
    used={j.get('receipt') for j in ledger['jobs'].values()}
    compiled=c.read(path.parent/'visual-prompts.json')
    if compiled.get('plan_sha256')!=job.get('plan_sha256') or c.plan_hash(compiled['images'][key])!=job.get('prompt_sha256'):
        return outcome('blocked',blocker='Unknown submission inputs changed; inspect original request before reconciling.')
    request={'prompt':compiled['images'][key]['prompt'],'prompt_sha256':job['prompt_sha256']}
    candidates=[j for j in observations.get('jobs',[]) if j.get('id') not in set(baseline)|used and correlated_job(j,request)]
    if observations.get('origin') not in ('https://flow.google.com','https://flow.google','https://labs.google'):
        return outcome('blocked',blocker='Reconciliation requires an observation from Flow.')
    if len(candidates)!=1 or not re.fullmatch(r'[A-Za-z0-9_-]{1,200}',str(candidates[0].get('id',''))):
        return outcome('needs_observation',blocker='A unique new provider receipt was not established.')
    queue._run_unlocked('accepted',path,asset=key,receipt=candidates[0]['id'],now=now,revision=revision)
    store.checkpoint(path.parent)
    return outcome('progress',{'asset':key,'receipt':candidates[0]['id'],'basis':'new job record with matching observed prompt or prompt digest'})


def reconcile(project: str, observations: dict) -> dict:
    path,_,_=location(project)
    try:
        with store.lock(path.parent): return _reconcile(path,observations)
    except store.Busy as error: return outcome('blocked',blocker=str(error))


async def advance(project: str, port, now: float | None = None) -> dict:
    try:
        path,plan,state=location(project)
        with store.lock(path.parent):
            c.approved(plan,state)
            report=path.parent/'semantic-review.json'
            checked=check_plan(plan,c.read(report) if report.exists() else None)
            if not checked['ready']: return outcome('blocked',checked,'Repair the internal plan review before media generation.')
            stamp=time.time() if now is None else now
            context_file=path.parent/'browser-context.json'
            if not context_file.exists():
                return outcome('needs_observation',blocker='Create/select the intended Flow project with execute_operation and save its observed project_id in browser-context.json. Never adopt a different open project silently.')
            context=c.read(context_file)
            revision=context.get('revision',1)
            cap=context.get('max_pending',3)
            status=queue._run_unlocked('next',path,now=stamp,max_pending=cap,revision=revision)
            store.checkpoint(path.parent)
            if status.get('unverified_assets'):
                return outcome('needs_observation',{'unverified_assets':status['unverified_assets']},
                    'Preserved files lack current original-download/job evidence. Reconcile their provider identities before using them as references; do not regenerate or mark them complete blindly.')
            if status['stale_references']: return outcome('blocked',blocker='Pending job references changed; reconcile before generating.')
            if status['unconfirmed']:
                observation=await observe(port,{'operation':'inspect_job'})
                return _reconcile(path,observation,now=stamp)
            if status.get('phase')=='blocked' and not status.get('in_flight'):
                return outcome('blocked',blocker='This image wave contains a confirmed failed job. Successful originals are preserved; reconcile failure within the existing budget before further generation.')
            packet=status['work_packet']
            if packet:
                delay=status['wait_seconds']
                if delay:
                    if now is not None: return outcome('waiting',wake=delay)
                    await asyncio.sleep(delay)
                    stamp=time.time()
                before=await observe(port,{'operation':'submit_image'})
                if before.get('project_id')!=context['project_id']:
                    return outcome('blocked',blocker='Select the bound Flow project in the configured browser.')
                dependencies={}
                for key in packet.get('references',[]):
                    item=state.get('assets',{}).get(key,{})
                    provider_id=item.get('provider_asset_id')
                    matches=[x for x in before['attachments'] if x['id']==provider_id]
                    if not provider_id or item.get('provenance',{}).get('status')!='verified-original' or len(matches)!=1:
                        return outcome('needs_observation',{'asset':packet['asset'],'required_reference':key},'Attach this actual saved reference through the selected browser, then call advance again.')
                    dependencies[provider_id]=key
                if dependencies:
                    proof={'references':{key:{'provider_asset_id':pid,'resolved_label':next(x['label'] for x in before['attachments'] if x['id']==pid)} for pid,key in dependencies.items()}}
                    evidence_file=path.parent/'composer-evidence.json';store.save(evidence_file,proof)
                    queue._run_unlocked('attachments',path,asset=packet['asset'],evidence=str(evidence_file),now=stamp,revision=revision)
                queue._run_unlocked('reserve',path,asset=packet['asset'],now=stamp,max_pending=cap,revision=revision)
                file=store.queue_file(path.parent,revision);ledger=c.read(file)
                ledger['jobs'][packet['asset']]['baseline_ids']=[j['id'] for j in before['jobs']]
                ledger['jobs'][packet['asset']]['controller']=True
                store.save(file,ledger);store.checkpoint(path.parent)
                import uuid
                operation_id=uuid.uuid4().hex
                store.record_event(path.parent,{'operation_id':operation_id,'status':'reserved','activation_method':'none'},packet['asset'])
                result=await execute_operation(port,{'operation':'submit_image','operation_id':operation_id,'project_id':context['project_id'],
                    'asset':packet['asset'],'prompt':packet['prompt'],'prompt_sha256':c.plan_hash({k:v for k,v in packet.items() if k!='asset'}),'dependencies':dependencies})
                store.record_event(path.parent,result,packet['asset'])
                if result['status']=='confirmed':
                    queue._run_unlocked('accepted',path,asset=packet['asset'],receipt=result['evidence']['receipt'],now=time.time() if now is None else now,revision=revision)
                elif result['status']=='blocked':
                    # No activation occurred. Archive the attempt; do not leave an invented pending job.
                    ledger=c.read(file);job=ledger['jobs'].pop(packet['asset'])
                    ledger.setdefault('unsubmitted_attempts',[]).append({'asset':packet['asset'],'at':job['at'],'status':'blocked'})
                    store.save(file,ledger)
                store.checkpoint(path.parent)
                response=outcome('progress' if result['status']=='confirmed' else 'needs_observation',result['evidence'],result.get('blocker'))
                if result.get('code'):response['code']=result['code']
                return response
            pending=status['pending']
            if pending:
                if status.get('collection_allowed'):
                    return outcome('needs_observation',{'ready_to_collect':status['ready_to_collect'],'phase':status['phase']},
                        'Call horror_download_asset for each ready original, one at a time. Preserve any failed jobs as blocked; no automatic replacement or dependent-wave submission is authorized by collection.')
                pending=status.get('in_flight') or pending
                ledger=c.read(store.queue_file(path.parent,revision))
                cursor=context.get('poll_cursor',0)%len(pending);key=pending[cursor]
                context['poll_cursor']=cursor+1;store.save(context_file,context)
                result=await execute_operation(port,{'operation':'inspect_job','project_id':context['project_id'],'receipt':ledger['jobs'][key]['receipt']})
                store.record_event(path.parent,result,key)
                if result['status']!='confirmed':
                    return outcome('needs_observation',result['evidence'],'Job inspection was missing, ambiguous or interrupted; inspect the bound provider project.')
                job_status=result['evidence'].get('job_status')
                if job_status in ('failed','rejected','cancelled','canceled'):
                    queue._run_unlocked('failed',path,asset=key,evidence='Observed explicit provider job status: '+job_status,revision=revision)
                    store.checkpoint(path.parent)
                    return outcome('progress',{'asset':key,'provider_status':job_status},'Provider reported this job failed; no automatic paid retry was performed.')
                if job_status in ('complete','completed','succeeded','ready'):
                    media_id=result['evidence'].get('media_id')
                    if not media_id:return outcome('needs_observation',result['evidence'],'Identify the actual media output associated with this job before downloading.')
                    ledger['jobs'][key].update(provider_media_id=media_id,provider_status='complete');store.save(store.queue_file(path.parent,revision),ledger)
                    store.checkpoint(path.parent)
                    return outcome('progress',{'asset':key,**result['evidence'],'next_action':'advance_queue'},
                        'Generation completed and capacity is free. Call advance again; dispatch remaining eligible prompts before downloading this wave.')
                if job_status not in ('pending','queued','running','generating','processing'):
                    return outcome('needs_observation',result['evidence'],'Provider status is unknown; inspect its actual job/card rather than waiting indefinitely.')
                return outcome('waiting',result['evidence'],wake=10)
            if not status['eligible']:
                compiled=c.read(path.parent/'visual-prompts.json');missing=[]
                for key in compiled['images']:
                    from runtime.asset_evidence import registered_asset_ready
                    if not registered_asset_ready(path,key,plan,state,compiled):missing.append(key)
                if missing:return outcome('blocked',{'missing_assets':missing},'Required current originals are missing or failed. Reconcile failures; start an explicit queue revision only within the existing replacement budget.')
                return outcome('complete')
            return outcome('waiting',wake=10)
    except store.Busy as error: return outcome('blocked',blocker=str(error))
    except HandoffError as error:
        return {**outcome('blocked',blocker=str(error)),'code':error.code}
    except (ValueError,KeyError,OSError):
        return outcome('blocked',blocker='Project/queue precondition failed; inspect local plan, approval and compiled prompts. No success is assumed.')


async def operate(project: str, request: dict, port) -> dict:
    """Expose non-submission routines through the same MCP session, with durable intents."""
    try:
        path,plan,state=location(project)
        with store.lock(path.parent):
            c.approved(plan,state)
            report=path.parent/'semantic-review.json'
            if not check_plan(plan,c.read(report) if report.exists() else None)['ready']:
                return outcome('blocked',blocker='Complete the internal plan review first.')
            operation=request.get('operation')
            if operation not in ('create_project','bind_project','select_ingredient','download_original','inspect_job'):
                return outcome('blocked',blocker='Use advance for reserved generation submissions.')
            context_file=path.parent/'browser-context.json'
            context=c.read(context_file) if context_file.exists() else {}
            intent_file=path.parent/'browser-operation-intent.json'
            if operation=='bind_project':
                project_id=request.get('project_id')
                c.need(re.fullmatch(r'[A-Za-z0-9_-]{1,200}',str(project_id or '')),'Supply the exact observed Flow project ID')
                c.need(not context.get('project_id') or context['project_id']==project_id,'A different project is already bound; do not replace it')
                observation=await observe(port,{'operation':'inspect_job'})
                c.need(observation.get('origin') in ('https://flow.google.com','https://flow.google') and observation.get('project_id')==project_id,
                       'Selected browser page does not match the requested Flow project')
                for other in c.PROJECTS.glob('*/browser-context.json'):
                    if other.resolve()!=context_file.resolve():
                        c.need(c.read(other).get('project_id')!=project_id,'This Flow project is already owned by another local plan')
                if intent_file.exists():
                    previous=c.read(intent_file)
                    c.need(previous.get('status') not in ('reserved','unknown') or previous.get('operation')=='create_project',
                           'Reconcile the existing non-creation browser intent first')
                    if previous.get('operation')=='create_project':
                        previous.update(status='confirmed',reconciled_project_id=project_id);store.save(intent_file,previous)
                if not context.get('project_id'):
                    store.save(context_file,{'project_id':project_id,'revision':1,'max_pending':3})
                return outcome('progress',{'project_id':project_id,'binding':'verified current selected browser project'})
            if intent_file.exists():
                intent=c.read(intent_file)
                if intent.get('status') in ('reserved','unknown'):
                    return outcome('needs_observation',blocker='Previous helper action is unresolved; inspect its actual result before another activation.')
            if operation=='create_project':
                if context.get('project_id'):return outcome('blocked',blocker='Project is already bound; do not create a duplicate.')
                action={'operation':operation}
            else:
                c.need(context.get('project_id'),'Bind the actual provider project first')
                action={'operation':operation,'project_id':context['project_id']}
                if operation=='select_ingredient':
                    asset=state.get('assets',{}).get(request.get('asset_id'),{})
                    c.need(asset.get('provenance',{}).get('status')=='verified-original','Use a verified saved reference')
                    action.update(ingredient_id=asset['provider_asset_id'],ingredient_label=request.get('ingredient_label'))
                    c.text(action['ingredient_label'],'Observed ingredient button label')
                else:
                    ledger=c.read(store.queue_file(path.parent,context.get('revision',1)))
                    job=ledger['jobs'][request['asset_id']]
                    action['receipt']=job['receipt']
                    if operation=='download_original':
                        c.need(job.get('provider_media_id'),'Inspect the completed job to bind its output first')
                        action['media_id']=job['provider_media_id']
            if request.get('mapping'):action['mapping']=request['mapping']
            import uuid
            intent={'schema':'adaptive.v1','operation_id':uuid.uuid4().hex,'status':'reserved','operation':operation}
            action['operation_id']=intent['operation_id']
            store.save(intent_file,intent)
            store.record_event(path.parent,{**intent,'activation_method':'none'})
            result=await execute_operation(port,action)
            intent.update(status=result['status']);store.save(intent_file,intent)
            store.record_event(path.parent,result,request.get('asset_id'))
            if result['status']=='confirmed' and operation=='create_project':
                store.save(context_file,{'project_id':result['evidence']['project_id'],'revision':1,'max_pending':3})
            if result['status']=='confirmed' and operation=='download_original':
                store.save(path.parent/'last-original-download.json',result['evidence'])
            response=outcome('progress' if result['status']=='confirmed' else 'needs_observation',result['evidence'],result.get('blocker'))
            if result.get('code'):response['code']=result['code']
            return response
    except HandoffError as error:
        return {**outcome('blocked',blocker=str(error)),'code':error.code}
    except (ValueError,KeyError,OSError,store.Busy):
        return outcome('blocked',blocker='Helper precondition failed; inspect bound project, saved references and pending intent.')
