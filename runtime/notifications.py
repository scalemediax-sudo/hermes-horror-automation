"""Send only brief deduplicated milestones or actionable errors to the bound owner."""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from runtime.settings import credentials
from runtime.telegram_api import Telegram
from studio import core as c


def notify(kind, *, project=None, stage=None, message=None, fix=None):
    if project:
        requested=Path(project)
        if not requested.is_absolute():requested=ROOT/requested
        if requested.is_dir():requested=requested/'plan.json'
        path,plan,state=c.project(requested)
        ledger=path.parent/'notifications.json'
    else:
        c.need(kind=='error','Milestones require a real project')
        ledger=ROOT/'.local/notifications.json'
    if kind=='milestone':
        c.approved(plan,state)
        if stage=='videos':
            from studio.gallery import require_continue
            require_continue(path,plan,state)
            for scene in plan['scenes']:
                number=str(scene['scene'])
                item=state.get('selections',{}).get(number,{})
                c.need(item.get('plan_sha256')==c.plan_hash(plan),'Finish selecting all current videos before announcing completion')
                reviews=state.get('reviews',{}).get(number,{}).get(item.get('batch'),{})
                fingerprint=c.input_fingerprint(path,plan,state,scene['scene'])
                c.need(set(reviews)=={'1','2','3','4'},'Finish all four take reviews before announcing completion')
                c.need(all(r.get('plan_sha256')==c.plan_hash(plan) and r.get('input_sha256')==fingerprint for r in reviews.values()),'Take reviews are stale after a plan/image change')
                c.need(len({r.get('url') for r in reviews.values()})==4,'Take reviews must identify four distinct videos')
                take=reviews.get(str(item.get('take')), {})
                c.need(take.get('verdict')=='pass' and item.get('review_sha256')==c.plan_hash(take) and item.get('source_url')==take.get('url'),'Selected take no longer matches a passing review')
                c.checked_file(path,item)
            text='All scene videos are generated and selected.'
        elif stage=='audio':
            c.ready(path,plan,state)
            text='Narration is ready.'
        else:raise ValueError('Only videos/audio milestones are supported. Images use the gallery; final delivery uses its file caption.')
        event={'stage':stage,'plan':c.plan_hash(plan)}
    else:
        c.need(isinstance(message,str) and message.strip(),'Provide the actual error')
        c.need(isinstance(fix,str) and fix.strip(),'Provide its fix or required next action')
        message=' '.join(message.split());fix=' '.join(fix.split())
        c.need(len(message)<=240 and len(fix)<=240,'Keep the error and fix brief, at most 240 characters each')
        text='Error: '+message+'\nFix: '+fix
        c.need(not re.search(r'nvapi-|\b\d{8,12}:[A-Za-z0-9_-]{25,}|gh[opusr]_[A-Za-z0-9]{20,}|https?://\S+[?&](?:token|key|secret)=',text,re.I),'Remove credentials and credential-bearing URLs from the error message')
        event={'error':message,'fix':fix}
    secrets=credentials();owner=secrets.get('TELEGRAM_ALLOWED_USERS','')
    c.need(owner.isdigit(),'Bind the Telegram owner first')
    event['owner']=owner;key=c.plan_hash(event)
    saved=c.read(ledger) if ledger.exists() else {'sent':{}}
    if key in saved['sent']:return {'sent':False,'duplicate':True}
    result=Telegram(secrets.get('TELEGRAM_BOT_TOKEN')).call('sendMessage',{'chat_id':owner,'text':text})
    saved['sent'][key]={'message_id':result['message_id'],'at':c.now()};c.save(ledger,saved)
    return {'sent':True,'kind':kind}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind',choices=['milestone','error']);parser.add_argument('--project')
    parser.add_argument('--stage',choices=['videos','audio']);parser.add_argument('--message');parser.add_argument('--fix')
    args=parser.parse_args()
    try:print(json.dumps(notify(**vars(args))))
    except (RuntimeError,ValueError,KeyError,OSError):
        print('Notification not sent. Check owner binding, actual stage completion and local notification state; credentials withheld.',file=sys.stderr)
        sys.exit(1)
