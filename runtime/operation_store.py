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


def checkpoint(project: Path):
    ledger = project/'submission-queue.json'
    data = json.loads(ledger.read_text(encoding='utf-8')) if ledger.exists() else {'jobs':{}}
    # Checkpoint is derived. Never read it to decide what to submit.
    save(project/'checkpoint.json', {'schema':'adaptive.v1','stage':'flow-images','jobs':data['jobs']})
