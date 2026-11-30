"""Track spaced Flow image submissions separately from generation completion."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from studio import core as c


def run(command,project,asset=None,receipt=None,revision=1,evidence=None):
    path=Path(project)
    if not path.is_absolute():path=ROOT/path
    if path.is_dir():path=path/'plan.json'
    path,plan,state=c.project(path);c.approved(plan,state)
    c.need(1<=revision<=999,'Revision must be between 1 and 999')
    def revision_file(number):return path.parent/('submission-queue.json' if number==1 else f'submission-queue-{number}.json')
    file=revision_file(revision)
    if revision>1 and not file.exists():
        previous=revision_file(revision-1)
        c.need(previous.exists(),'Preserve and finish the previous queue revision before starting another')
        c.need(all(j.get('status') in ('complete','failed') for j in c.read(previous)['jobs'].values()),'Reconcile all previous jobs before starting a regeneration revision')
    ledger=c.read(file) if file.exists() else {'jobs':{},'last_submit':0}
    jobs=ledger['jobs'];current=c.plan_hash(plan)
    tasks={a['id']:[] for a in plan['characters']+plan['backgrounds']}
    for scene in plan['scenes']:
        tasks[f'opening-{scene["scene"]:03}']=[scene['background'],*scene['opening_characters']]
    def exists(key):
        item=state.get('assets',{}).get(key,{})
        if item.get('plan_sha256')!=current:return False
        try:c.checked_file(path,item);return True
        except (ValueError,KeyError,OSError):return False
    def dependency_hashes(key):
        return {dep:state['assets'][dep]['sha256'] for dep in tasks[key] if exists(dep)}
    pending=[key for key,job in jobs.items() if job['status'] in ('submitting','accepted')]
    uncertain=[key for key in pending if jobs[key]['status']=='submitting']
    stale=[key for key in pending if key not in tasks or
           len(dependency_hashes(key))!=len(tasks[key]) or jobs[key].get('dependencies',{})!=dependency_hashes(key)]
    c.need(not any(jobs[key]['plan_sha256']!=current for key in pending),'Reconcile old-plan pending jobs before changing the submission plan')
    delay=max(0,5-(time.time()-ledger.get('last_submit',0)))
    eligible=[key for key,deps in tasks.items() if not exists(key) and key not in jobs and all(exists(dep) for dep in deps)]
    if command=='status':
        return {'eligible':eligible,'pending':pending,'unconfirmed':uncertain,'stale_references':stale,'wait_seconds':round(delay,2),
                'next':'Reconcile unconfirmed/stale submission' if uncertain or stale else ('Collect pending results' if len(pending)>=3 or not eligible else 'Submit next ready image after wait_seconds'),
                'note':'Queue readiness is not proof that the provider permits another job. Respect the actual UI capacity.'}
    c.need(asset in tasks,'Unknown image asset ID')
    if command=='reserve':
        c.need(not uncertain,'Do not submit another image while the previous submission is unconfirmed')
        c.need(not stale,'Reconcile pending images whose input references changed')
        c.need(len(pending)<3,'Collect pending results before exceeding the three-job window')
        c.need(delay==0,'Wait at least five seconds between submissions')
        c.need(asset in eligible,'Asset already submitted/generated, or references not ready')
        jobs[asset]={'status':'submitting','plan_sha256':current,'dependencies':dependency_hashes(asset),'at':c.now()}
        ledger['last_submit']=time.time()
    elif command=='accepted':
        c.need(jobs.get(asset,{}).get('status')=='submitting','Reserve this asset before submitting')
        c.text(receipt,'Observed provider job ID or distinct queue-card ID')
        c.need(len(receipt)<=200 and not any(x in receipt for x in ('?','http','token=')),'Store an opaque job/card ID, not a token or signed URL')
        c.need(not any(j.get('receipt')==receipt for key,j in jobs.items() if key!=asset),'Receipt already belongs to another asset')
        jobs[asset].update(status='accepted',receipt=receipt)
        # Start the spacing interval at observed acceptance, not at an earlier failed click.
        ledger['last_submit']=time.time()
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
    parser.add_argument('command',choices=['status','reserve','accepted','complete','failed'])
    parser.add_argument('--project',required=True);parser.add_argument('--asset');parser.add_argument('--receipt')
    parser.add_argument('--revision',type=int,default=1)
    parser.add_argument('--evidence')
    try:print(json.dumps(run(**vars(parser.parse_args())),ensure_ascii=False,indent=2))
    except (RuntimeError,ValueError,KeyError,OSError) as error:
        print('QUEUE: '+str(error),file=sys.stderr);sys.exit(1)
