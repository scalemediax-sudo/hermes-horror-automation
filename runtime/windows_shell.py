"""Resolve Git for Windows Bash without ever selecting the Windows WSL launcher."""
import os
from pathlib import Path
import shutil


def find_git_bash(preferred=None):
    candidates=[]
    if preferred:candidates.append(Path(preferred).expanduser())
    git=shutil.which('git')
    if git:
        root=Path(git).resolve().parent.parent
        candidates.extend([root/'bin/bash.exe',root/'usr/bin/bash.exe'])
    for name in ('ProgramFiles','ProgramFiles(x86)'):
        base=os.environ.get(name)
        if base:candidates.append(Path(base)/'Git/bin/bash.exe')
    local=os.environ.get('LOCALAPPDATA')
    if local:candidates.append(Path(local)/'Programs/Git/bin/bash.exe')
    for candidate in candidates:
        # Require the Git/MSYS runtime layout, not just an executable named bash.
        if candidate.name.lower()!='bash.exe' or not candidate.is_file():continue
        if candidate.parent.name.lower()=='bin' and candidate.parent.parent.name.lower()=='usr':
            root=candidate.parent.parent.parent
        else:root=candidate.parent.parent
        if (root/'usr/bin/msys-2.0.dll').is_file() and (root/'cmd/git.exe').is_file():
            return str(candidate.resolve())
    raise RuntimeError('Git for Windows Bash is missing. Install full Git for Windows, or set HERMES_GIT_BASH_PATH in the repository .env to its bin/bash.exe. Windows System32/bash.exe (WSL) is not supported.')


def configure(config,preferred=None):
    if os.name!='nt':return None
    executable=find_git_bash(preferred)
    servers=config.get('mcp_servers',{})
    playwright=servers.get('playwright',{})
    args=playwright.get('args')
    if isinstance(args,list):
        if '--timeout-action' in args:
            index=args.index('--timeout-action')
            if index+1>=len(args):raise RuntimeError('Playwright timeout argument is incomplete; repair local MCP configuration.')
            args[index+1]='15000'
        else:args.extend(['--timeout-action','15000'])
        if '--caps' in args:
            index=args.index('--caps')
            if index+1>=len(args):raise RuntimeError('Playwright capability argument is incomplete; repair MCP configuration.')
            caps=[v.strip() for v in args[index+1].split(',') if v.strip()]
            if 'vision' not in caps:caps.append('vision')
            args[index+1]=','.join(caps)
        else:args.extend(['--caps','vision'])
    return executable
