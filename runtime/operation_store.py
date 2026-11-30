"""OS-held project lock and atomic operation journal. No timeout-based unlocking."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import tempfile


class Busy(RuntimeError):
    pass


@contextmanager
def lock(project: Path):
    project.mkdir(parents=True, exist_ok=True)
    file = (project / '.operation.lock').open('a+b')
    held = False
    try:
        if file.seek(0, 2) == 0:
            file.write(b'0'); file.flush()
        file.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            held = True
        except OSError:
            raise Busy('Another controller owns this project; retry after it yields.') from None
        yield
    finally:
        if held:
            file.seek(0)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(file, fcntl.LOCK_UN)
        file.close()


def save(file: Path, value: dict):
    file.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=file.parent, prefix='.'+file.name, suffix='.tmp')
    try:
        with os.fdopen(handle, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2); stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
        os.replace(name, file)
    finally:
        if Path(name).exists(): Path(name).unlink()


def queue_file(project: Path, revision: int = 1):
    if type(revision) is not int or not 1<=revision<=999:raise ValueError('Invalid queue revision.')
    return project/('submission-queue.json' if revision==1 else f'submission-queue-{revision}.json')


def active_revision(project: Path):
    context=project/'browser-context.json'
    return json.loads(context.read_text(encoding='utf-8')).get('revision',1) if context.exists() else 1


def record_event(project: Path, result: dict, asset: str | None = None):
    import re
    file=project/'operation-events.json'
    data=json.loads(file.read_text(encoding='utf-8')) if file.exists() else {'schema':'adaptive.v1','events':[]}
    # No tool payloads, URLs, prompts, account data or arbitrary prose.
    event={k:result.get(k) for k in ('operation_id','status','activation_method')}
    if not re.fullmatch(r'[a-f0-9]{32}',str(event['operation_id'])):raise ValueError('Missing operation identity.')
    if event['status'] not in ('reserved','confirmed','unknown','blocked','failed'):raise ValueError('Invalid event outcome.')
    if event['activation_method'] not in ('none','locator','mouse'):raise ValueError('Invalid activation method.')
    event['asset']=asset if asset and re.fullmatch(r'[A-Za-z0-9_-]{1,100}',asset) else None
    event['revision']=active_revision(project)
    event['result_observed']=bool(result.get('evidence'))
    reason=result.get('recovery_reason','none')
    event['recovery_reason']=reason if reason in ('none','visibility','actionability','layout_change','transport','download','uncertain') else 'uncertain'
    event['recovery_attempted']=event['activation_method']=='mouse'
    data['events'].append(event);save(file,data)


def checkpoint(project: Path, revision: int | None = None):
    revision=active_revision(project) if revision is None else revision
    ledger = queue_file(project,revision)
    data = json.loads(ledger.read_text(encoding='utf-8')) if ledger.exists() else {'jobs':{}}
    # Checkpoint is derived. Never read it to decide what to submit.
    save(project/'checkpoint.json', {'schema':'adaptive.v1','stage':'flow-images','revision':revision,'jobs':data['jobs']})
