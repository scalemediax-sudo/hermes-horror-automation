"""Track spaced Flow image submissions separately from generation completion."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from studio import core as c


def run(command,project,asset=None,receipt=None,revision=None,evidence=None,now=None,max_pending=3):
    from runtime.operation_store import lock, active_revision, checkpoint
    path,_,_=c.project(project)
    with lock(path.parent):
        if revision is None:revision=active_revision(path.parent)
        result=_run_unlocked(command,path,asset,receipt,revision,evidence,now,max_pending)
        if command not in ('status','next'):
            checkpoint(path.parent)
        return result


def _run_unlocked(command,project,asset=None,receipt=None,revision=1,evidence=None,now=None,max_pending=3):
    stamp=time.time() if now is None else now
    c.need(type(max_pending) is int and 1<=max_pending<=3,'Local pending cap must be between one and three')
    path,plan,state=c.project(project);c.approved(plan,state)
    if command!='status':
        from runtime.run_lifecycle import require_active
        require_active(path)
    c.need(1<=revision<=999,'Revision must be between 1 and 999')
    def revision_file(number):return path.parent/('submission-queue.json' if number==1 else f'submission-queue-{number}.json')
    file=revision_file(revision)
    if revision>1 and not file.exists():
        previous=revision_file(revision-1)
        c.need(previous.exists(),'Preserve and finish the previous queue revision before starting another')
        c.need(all(j.get('status') in ('complete','failed') for j in c.read(previous)['jobs'].values()),'Reconcile all previous jobs before starting a regeneration revision')
    ledger=c.read(file) if file.exists() else {'jobs':{},'last_submit':0}
    jobs=ledger['jobs'];current=c.plan_hash(plan)
    compiled_file=path.parent/'visual-prompts.json'
    c.need(compiled_file.exists(),'Compile the original-style prompts first: runtime/visual_prompts.py --project PLAN')
    compiled=c.read(compiled_file)
    c.need(compiled.get('plan_sha256')==current,'Compiled prompts are stale; rebuild after the locked plan changes')
    tasks={a['id']:[] for a in plan['characters']+plan['backgrounds']}
    for scene in plan['scenes']:
        tasks[f'opening-{scene["scene"]:03}']=[scene['background'],*scene['opening_characters']]
    def exists(key):
        from runtime.asset_evidence import registered_asset_ready
        return registered_asset_ready(path,key,plan,state,compiled)
    def dependency_hashes(key):
        return {dep:state['assets'][dep]['sha256'] for dep in tasks[key] if exists(dep)}
    pending=[key for key,job in jobs.items() if job['status'] in ('submitting','accepted')]
    # A completed provider image still awaits original-file collection, but no
    # longer occupies a generation slot. Output identity must be observed.
    in_flight=[key for key in pending if not jobs[key].get('provider_media_id')]
    uncertain=[key for key in pending if jobs[key]['status']=='submitting']
    stale=[key for key in pending if key not in tasks or
           len(dependency_hashes(key))!=len(tasks[key]) or jobs[key].get('dependencies',{})!=dependency_hashes(key) or
           jobs[key].get('prompt_sha256')!=c.plan_hash(compiled['images'][key])]
    c.need(not any(jobs[key]['plan_sha256']!=current for key in pending),'Reconcile old-plan pending jobs before changing the submission plan')
    delay=max(0,5-(stamp-ledger.get('last_submit',0)))
    eligible=[key for key,deps in tasks.items() if not exists(key) and key not in jobs and all(exists(dep) for dep in deps)]
    # Original manual process: character wave, empty-background wave, openings.
    missing_characters={a['id'] for a in plan['characters'] if not exists(a['id'])}
    missing_backgrounds={a['id'] for a in plan['backgrounds'] if not exists(a['id'])}
    if missing_characters:eligible=[key for key in eligible if key in missing_characters]
    elif missing_backgrounds:eligible=[key for key in eligible if key in missing_backgrounds]
    wave='characters' if missing_characters else 'backgrounds' if missing_backgrounds else 'openings'
    wave_keys=[asset['id'] for asset in plan['characters']] if wave=='characters' else (
        [asset['id'] for asset in plan['backgrounds']] if wave=='backgrounds' else [f'opening-{scene["scene"]:03}' for scene in plan['scenes']])
    failed_wave=[key for key in wave_keys if jobs.get(key,{}).get('status')=='failed' and not exists(key)]
    wave_waiting=[key for key in wave_keys if key in in_flight]
    collect_ready=[key for key in wave_keys if key in pending and jobs[key].get('provider_media_id')]
    # Save successful originals in a failed wave so an evidence-backed later
    # revision can proceed. Failure never unlocks more dispatch/dependencies.
    salvage_allowed=bool(failed_wave and collect_ready and not (uncertain or stale or wave_waiting))
    collection_allowed=not (eligible or uncertain or stale or failed_wave or wave_waiting) or salvage_allowed
    phase=('reconcile' if uncertain or stale else 'salvage' if salvage_allowed else 'blocked' if failed_wave else
           ('dispatch' if len(in_flight)<max_pending else 'wait_capacity') if eligible else
           'wait_generation' if wave_waiting else 'collect' if any(not exists(key) for key in wave_keys) else 'complete')
    attachments=ledger.setdefault('attachments',{})
    if command in ('status','next'):
        can_submit=bool(eligible and not uncertain and not stale and not failed_wave and len(in_flight)<max_pending)
        next_key=eligible[0] if can_submit else None
        return {'eligible':eligible,'pending':pending,'unconfirmed':uncertain,'stale_references':stale,'wait_seconds':round(delay,2),
                'next':{'reconcile':'Reconcile unconfirmed/stale submission','blocked':'Reconcile failed images; do not regenerate blindly',
                        'dispatch':'Submit next ready image after wait_seconds; do not download yet',
                        'wait_capacity':'Observe generation completion to free capacity; do not download yet',
                        'wait_generation':'Observe the remaining generation outputs; do not download yet',
                        'salvage':'Save completed originals from the failed wave; keep failed jobs blocked and do not generate replacements blindly',
                        'collect':'Download/register current-wave originals one at a time','complete':'All current originals are verified'}[phase],
                'work_packet':{'asset':next_key,**compiled['images'][next_key]} if next_key else None,
                'unverified_assets':[key for key in tasks if key in state.get('assets',{}) and not exists(key)],
                'do_not_wait_for_completion':can_submit,
                'wave':wave,'phase':phase,'in_flight':in_flight,'collection_allowed':collection_allowed,
                'ready_to_collect':collect_ready if collection_allowed else [],
                'owner_action_required':False,
                'operator_action':'continue_automatically',
                'note':'Queue readiness is not proof that the provider permits another job. Respect the actual UI capacity.'}
    c.need(asset in tasks,'Unknown image asset ID')
    if command=='attachments':
        c.need(bool(tasks[asset]),'This asset does not use scene reference attachments')
        c.text(evidence,'Path to current composer attachment evidence JSON')
        proof=c.read(evidence)
        c.need(set(proof.get('references',{}))==set(tasks[asset]),'Verify exactly the required background and opening character attachments')
        for ref,item in proof['references'].items():
            c.need(exists(ref),'Required reference has not been downloaded/inspected/registered')
            c.text(item.get('provider_asset_id'),'Actual saved Flow ingredient/media ID')
            c.text(item.get('resolved_label'),'Observed resolved tag/chip/attachment label')
            c.need(item['provider_asset_id']==state['assets'][ref].get('provider_asset_id'),
                   'Composer attachment identity differs from the registered original reference')
        attachments[asset]={'references':proof['references'],'dependencies':dependency_hashes(asset),
                            'prompt_sha256':c.plan_hash(compiled['images'][asset]),'verified_at':stamp}
    elif command=='reserve':
        c.need(not failed_wave,'Reconcile failed images in this wave before further reservations; no automatic retry or continuation is authorized')
        c.need(not uncertain,'Do not submit another image while the previous submission is unconfirmed')
        c.need(not stale,'Reconcile pending images whose input references changed')
        c.need(len(in_flight)<max_pending,'Observe generation completion before exceeding the local job window; downloads do not free generation capacity')
        c.need(delay==0,'Wait at least five seconds between submissions')
        c.need(asset in eligible,'Asset already submitted/generated, or references not ready')
        if tasks[asset]:
            proof=attachments.get(asset,{})
            c.need(proof.get('dependencies')==dependency_hashes(asset) and proof.get('prompt_sha256')==c.plan_hash(compiled['images'][asset]) and 0<=stamp-proof.get('verified_at',0)<=120,
                   'Verify this composer\'s actual saved reference tags/attachments and record attachments immediately before submit')
            attachments.pop(asset,None)
        jobs[asset]={'status':'submitting','plan_sha256':current,'dependencies':dependency_hashes(asset),
                     'prompt_sha256':c.plan_hash(compiled['images'][asset]),'at':c.now(),'not_before':stamp}
        if tasks[asset]:
            jobs[asset].update(references=proof['references'],attachment_verified_at=proof['verified_at'])
        ledger['last_submit']=stamp
    elif command=='accepted':
        c.need(jobs.get(asset,{}).get('status')=='submitting','Reserve this asset before submitting')
        c.text(receipt,'Observed provider job ID or distinct queue-card ID')
        c.need(len(receipt)<=200 and not any(x in receipt for x in ('?','http','token=')),'Store an opaque job/card ID, not a token or signed URL')
        c.need(not any(j.get('receipt')==receipt for key,j in jobs.items() if key!=asset),'Receipt already belongs to another asset')
        jobs[asset].update(status='accepted',receipt=receipt)
        # Start the spacing interval at observed acceptance, not at an earlier failed click.
        ledger['last_submit']=stamp
    elif command=='failed':
        c.need(jobs.get(asset,{}).get('status') in ('submitting','accepted'),'Only pending jobs can be archived as failed')
        c.text(evidence,'Observed explicit rejection/failure, or completed result invalidated by changed references')
        c.need(len(evidence)<=500,'Keep failure evidence concise; no raw account/network payloads')
        jobs[asset].update(status='failed',evidence=evidence,failed_at=c.now())
    else:
        c.need(jobs.get(asset,{}).get('status')=='accepted','Record actual job acceptance first')
        if asset in stale:
            # Registration happens before completion. Remove the stale logical
            # selection while retaining its content-addressed file for recovery.
            state.get('assets',{}).pop(asset,None);c.update(path,state)
            raise ValueError('Image references changed after submission; stale asset registration invalidated. Preserve the output file and reconcile the job.')
        c.need(exists(asset),'Download, inspect and register the exact image before marking complete')
        jobs[asset]['status']='complete'
    c.save(file,ledger)
    return {'recorded':command,'asset':asset}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['status','next','attachments','reserve','accepted','complete','failed'])
    parser.add_argument('--project',required=True);parser.add_argument('--asset');parser.add_argument('--receipt')
    parser.add_argument('--revision',type=int,default=None)
    parser.add_argument('--evidence')
    try:print(json.dumps(run(**vars(parser.parse_args())),ensure_ascii=False,indent=2))
    except (RuntimeError,ValueError,KeyError,OSError) as error:
        print('QUEUE: '+str(error),file=sys.stderr);sys.exit(1)
