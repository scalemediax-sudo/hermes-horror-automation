"""Advance an approved Flow queue through the existing browser connection."""
import asyncio
import re
import time
from pathlib import Path
from studio import core as c
from runtime import submission_queue as queue
from runtime import operation_store as store
from runtime.browser_operations import execute_operation
from runtime.flow_operations import observe
from runtime.plan_checks import check_plan


def outcome(state, evidence=None, blocker=None, wake=0):
    return {'schema':'adaptive.v1','state':state,'evidence':evidence or {},'blocker':blocker,'next_wake_seconds':wake}


def location(project):
    path=Path(project)
    if not path.is_absolute(): path=c.ROOT/path
    if path.is_dir(): path=path/'plan.json'
    return c.project(path)


def _reconcile(path, observations, now=None):
    context=c.read(path.parent/'browser-context.json')
    if observations.get('project_id') != context.get('project_id'):
        return outcome('blocked',blocker='Observation belongs to another project.')
    file=path.parent/'submission-queue.json'
    ledger=c.read(file) if file.exists() else {'jobs':{}}
    uncertain=[(key,j) for key,j in ledger['jobs'].items() if j['status']=='submitting']
    if len(uncertain)!=1: return outcome('needs_observation',blocker='No unique unknown submission to reconcile.')
    key,job=uncertain[0]
    baseline=job.get('baseline_ids')
    if baseline is None: return outcome('needs_observation',blocker='Legacy reservation lacks a baseline; inspect original job identity manually.')
    used={j.get('receipt') for j in ledger['jobs'].values()}
    candidates=[j for j in observations.get('jobs',[]) if j.get('id') not in set(baseline)|used]
    if len(candidates)!=1 or not re.fullmatch(r'[A-Za-z0-9_-]{1,200}',str(candidates[0].get('id',''))):
        return outcome('needs_observation',blocker='A unique new provider receipt was not established.')
    queue._run_unlocked('accepted',path,asset=key,receipt=candidates[0]['id'],now=now)
    store.checkpoint(path.parent)
    return outcome('progress',{'asset':key,'receipt':candidates[0]['id'],'basis':'unique new UI receipt; manual concurrent submissions must be excluded'})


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
            cap=context.get('max_pending',3)
            status=queue._run_unlocked('next',path,now=stamp,max_pending=cap)
            store.checkpoint(path.parent)
            if status['stale_references']: return outcome('blocked',blocker='Pending job references changed; reconcile before generating.')
            if status['unconfirmed']:
                observation=await observe(port,{'operation':'inspect_job'})
                return _reconcile(path,observation,now=stamp)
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
                    queue._run_unlocked('attachments',path,asset=packet['asset'],evidence=str(evidence_file),now=stamp)
                queue._run_unlocked('reserve',path,asset=packet['asset'],now=stamp,max_pending=cap)
                file=path.parent/'submission-queue.json';ledger=c.read(file)
                ledger['jobs'][packet['asset']]['baseline_ids']=[j['id'] for j in before['jobs']]
                ledger['jobs'][packet['asset']]['controller']=True
                store.save(file,ledger);store.checkpoint(path.parent)
                result=await execute_operation(port,{'operation':'submit_image','project_id':context['project_id'],
                    'asset':packet['asset'],'prompt':packet['prompt'],'dependencies':dependencies})
                if result['status']=='confirmed':
                    queue._run_unlocked('accepted',path,asset=packet['asset'],receipt=result['evidence']['receipt'],now=time.time() if now is None else now)
                elif result['status']=='blocked':
                    # No activation occurred. Archive the attempt; do not leave an invented pending job.
                    ledger=c.read(file);job=ledger['jobs'].pop(packet['asset'])
                    ledger.setdefault('unsubmitted_attempts',[]).append({'asset':packet['asset'],'at':job['at'],'status':'blocked'})
                    store.save(file,ledger)
                store.checkpoint(path.parent)
                return outcome('progress' if result['status']=='confirmed' else 'needs_observation',result['evidence'],result.get('blocker'))
            pending=status['pending']
            if pending:
                ledger=c.read(path.parent/'submission-queue.json');key=pending[0]
                result=await execute_operation(port,{'operation':'inspect_job','project_id':context['project_id'],'receipt':ledger['jobs'][key]['receipt']})
                if result['status']=='confirmed' and result['evidence'].get('job_status') in ('complete','completed','succeeded','ready'):
                    return outcome('needs_observation',{'asset':key,**result['evidence']},'Download the original and inspect/register its asset evidence, then complete the queue item.')
                return outcome('waiting',result['evidence'],wake=10)
            if not status['eligible']: return outcome('complete')
            return outcome('waiting',wake=10)
    except store.Busy as error: return outcome('blocked',blocker=str(error))
    except (ValueError,KeyError,OSError):
        return outcome('blocked',blocker='Project/queue precondition failed; inspect local plan, approval and compiled prompts. No success is assumed.')
