"""Local settings; never return secret values in a status report."""
import os
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT/'.local'


def read_env(path):
    result = {}
    path = Path(path)
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if not line.strip() or line.lstrip().startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            key = key.strip()
            if re.fullmatch(r'[A-Z][A-Z0-9_]*', key):
                result[key] = value.strip().strip('"').strip("'")
    return result


def write_env(path, values):
    path = Path(path)
    lines = path.read_text(encoding='utf-8-sig').splitlines() if path.exists() else []
    pending = dict(values)
    output = []
    for line in lines:
        key = line.split('=', 1)[0].strip() if '=' in line and not line.lstrip().startswith('#') else None
        if key in values:
            if key in pending:
                output.append(key+'='+pending.pop(key))
        else:
            output.append(line)
    output += [k+'='+v for k,v in pending.items()]
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix+'.tmp')
    temporary.write_text('\n'.join(output)+'\n', encoding='utf-8')
    temporary.replace(path)


def credentials():
    values = read_env(ROOT/'.env')
    home = LOCAL/'hermes-home'
    values.update(read_env(home/'.env'))
    return values
