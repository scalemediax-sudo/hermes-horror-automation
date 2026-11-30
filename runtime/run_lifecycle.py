"""Separate a production run from Hermes's conversation and tool iteration state."""
from dataclasses import replace
from pathlib import Path
import re
import uuid
from studio import core as c
from runtime.operation_store import lock, save

_forwarded=set()


def intent(text):
    text=' '.join(str(text).casefold().strip().split()).strip(' .!')
    command=re.fullmatch(r'/(new|stop)(?:@[a-z0-9_]+)?(?:\s+.*)?',text)
    if command:return command[1]
    if text in {'/new','new generation','new video','new run','fresh generation','fresh start','start over','start from scratch'}:return 'new'
    if text in {'/stop','stop','stop generation','stop the generation','stop this generation','stop that generation','stop the current generation','stop automation',
                'stop the automation','cancel generation','cancel this generation','cancel that generation','cancel the current generation'}:return 'stop'
    prefix=r'(?:(?:okay|ok|now|hey)[, ]+)?(?:please\s+)?(?:(?:i want (?:you )?to|can you|could you|let\x27s|lets)\s+)?'
    if re.fullmatch(prefix+r'(?:start|create|make|begin)\s+(?:(?:a|the|completely|brand)\s+)*(?:new|fresh|another)\s+(?:generation|video|run|project|automation)(?:\s+(?:again|now|please|from scratch))*(?:\s+with\s+.+)?',text):return 'new'
    return None


def control_file():return c.LOCAL/'run-control.json'


def require_active(project):
    file=control_file()
    if not file.exists():return  # Legacy installs remain readable until a lifecycle transition.
    state=c.read(file)
    c.need(state.get('status')=='active','The generation is paused or awaiting fresh intake; do not resume an old project')
    c.need(Path(state['active_project']).resolve()==Path(project).resolve(),'This is not the active generation project; preserve the old project and use the fresh one')


def transition(action,message_id=None):
    with lock(c.LOCAL/'run-control-lock'):
        file=control_file();old=c.read(file) if file.exists() else {}
        if message_id and old.get('request_message')==message_id:return old,False
        config=c.config();previous=config.get('current_project') or old.get('previous_project')
        record={'id':uuid.uuid4().hex,'status':'awaiting_intake' if action=='new' else 'paused',
                'previous_project':previous,'request_message':message_id,'at':c.now()}
        if action=='stop':
            record['paused_project']=config.get('current_project') or (old.get('active_project') if old.get('status')=='active' else old.get('paused_project'))
        # Fence first: stale explicit --project tool calls are blocked even if
        # the process exits before clearing the convenience config pointer.
        save(file,record)
        config.pop('current_project',None);save(c.LOCAL/'config.json',config)
        return record,True


def bind_new_project(project,request_id=None):
    path=Path(project).resolve()
    c.need(path.is_relative_to(c.PROJECTS.resolve()) and path.is_file(),'New project must exist inside this workspace')
    with lock(c.LOCAL/'run-control-lock'):
        file=control_file();old=c.read(file) if file.exists() else {}
        if old.get('status')=='awaiting_intake' or request_id is not None:
            c.need(old.get('status')=='awaiting_intake' and request_id==old.get('id'),
                   'Fresh intake request was superseded or its request ID is missing; use the latest owner request')
        previous=old.get('previous_project') or c.config().get('current_project')
        if previous:
            prior=Path(previous);prior=prior if prior.is_absolute() else c.ROOT/prior
            c.need(prior.resolve()!=path,'Fresh generation must use a distinct project folder')
        record={'id':old.get('id') if old.get('status')=='awaiting_intake' else uuid.uuid4().hex,
                'status':'active','active_project':str(path),'previous_project':previous,
                'request_message':old.get('request_message'),'at':c.now()}
        save(file,record)
        config=c.config();config['current_project']=path.relative_to(c.ROOT.resolve()).as_posix()
        save(c.LOCAL/'config.json',config)
        return record


def resume_project(project):
    path,_,_=c.project(project)
    c.need(path.resolve().is_relative_to(c.PROJECTS.resolve()),'Resume only a project in this workspace')
    with lock(c.LOCAL/'run-control-lock'):
        file=control_file();old=c.read(file) if file.exists() else {}
        save(file,{'id':uuid.uuid4().hex,'status':'active','active_project':str(path.resolve()),
                   'previous_project':c.config().get('current_project') or old.get('previous_project'),
                   'request_message':old.get('request_message'),'at':c.now()})
        config=c.config();config['current_project']=path.resolve().relative_to(c.ROOT.resolve()).as_posix()
        save(c.LOCAL/'config.json',config)


async def route(adapter,event):
    if id(event) in _forwarded or getattr(event,'internal',False) or getattr(event,'media_urls',None):return False
    action=intent(event.text)
    if str(event.text).strip().casefold() in {'continue','resume','resume previous generation','resume the previous generation'}:action='resume'
    if not action:return False
    source=event.source
    platform=getattr(getattr(source,'platform',None),'value',getattr(source,'platform',None))
    if platform!='telegram' or getattr(source,'chat_type',None)!='dm':return False
    from runtime.settings import credentials
    owner=credentials().get('TELEGRAM_ALLOWED_USERS','')
    if not owner or str(source.user_id)!=owner or str(source.chat_id)!=owner:return False
    if action=='resume':
        file=control_file();state=c.read(file) if file.exists() else {}
        if state.get('status')=='paused' and state.get('paused_project'):
            paused=Path(state['paused_project']);resume_project(paused if paused.is_absolute() else c.ROOT/paused)
        return False  # Continue remains ordinary user input; fresh intake never resumes history.
    incoming_id=event.message_id or getattr(source,'message_id',None) or uuid.uuid4().hex
    message_id=str(source.chat_id)+':'+str(incoming_id)
    record,created=transition(action,message_id)
    if not created:return True
    # Reuse upstream's cancellation/session handoff, rather than steering an
    # existing agent into a new project with its old conversation history.
    native=replace(event,text='/new' if action=='new' else '/stop')
    _forwarded.add(id(native))
    try:await adapter.handle_message(native)
    finally:_forwarded.discard(id(native))
    if action=='new':
        latest=c.read(control_file())
        if latest.get('id')!=record['id'] or latest.get('status')!='awaiting_intake':return True
        text=(f'[Fresh generation request {record["id"]}]\n'
              'The owner requested a completely new generation. The previous project is preserved and inactive. '
              'Start new-script intake using the original request below. Ask only for missing script choice/duration; if a script is supplied, preserve it. '
              'Use a distinct studio project folder and fresh provider projects; do not resume any previous plan, script, queue or gallery. '
              f'When creating the project, pass --request-id {record["id"]} to studio.py new; a superseded request must not activate a project. '
              'Keep saved browser, voice and intro preferences.\nOriginal owner request: '+event.text)
        followup=replace(event,text=text)
        _forwarded.add(id(followup))
        try:await adapter.handle_message(followup)
        finally:_forwarded.discard(id(followup))
    return True


def apply(source):
    file=Path(source)/'gateway/platforms/base.py';text=file.read_text(encoding='utf-8')
    marker='# Horror Studio: fresh generation intent uses native cancellation and a new run fence.'
    if marker not in text:
        start=text.index('    async def handle_message(self, event: MessageEvent) -> None:')
        before=text[:start];body=text[start:];old='        coerce_plaintext_gateway_command(event)'
        c.need(body.count(old)==1,'Pinned adapter message entry changed; refusing an unverified lifecycle patch')
        new='''        # Horror Studio: fresh generation intent uses native cancellation and a new run fence.
        from runtime.run_lifecycle import route as route_horror_run
        if await route_horror_run(self, event):
            return

'''+old
        file.write_text(before+body.replace(old,new,1),encoding='utf-8')
    return {'fresh_generation_routing':True}
