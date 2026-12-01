"""Application-level ownership of production records; no arbitrary agent shell/code."""
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
from studio import core as c

READ_TOOLS={'read_file','search_files','find_files','list_directory','file_search','skills_list','skill_view',
            'tool_search','tool_describe','tool_call','clarify','todo','memory','think','reasoning'}
STUDIO={'doctor','status','validate','preflight','new','resume','accept-script','gallery-prepare','gallery-send',
        'gallery-decision','replacement-batch','choose-voice','review-take','select','audio','ready','edit',
        'motion-prompt','voices','onboarding-status','browser-check','intro'}
SCRIPTS={'studio.py':STUDIO,'runtime/submission_queue.py':{'status','next','reserve','accepted','attachments','failed'},
         'runtime/visual_prompts.py':None,'runtime/plan_checks.py':None,'runtime/notifications.py':{'milestone','error'}}


def _error():
    return json.dumps({'error':'Production records are tool-owned. Use horror_download_asset for originals and registration. '
        'Terminal accepts only python studio.py or the documented workflow CLIs, without cd, shell operators or inline code. '
        'Use read_file for documents and write_file only for unapproved plan.json, semantic-review.json or speech text inputs. '
        'Do not patch state, queues, evidence, runtime or source files.','code':'production_record_protected'})


def safe_terminal(arguments):
    command=arguments.get('command','')
    if not isinstance(command,str) or any(x in command for x in (';','&','|','`','$','\n','\r','>','<')):return _error()
    try:parts=shlex.split(command,posix=True)
    except ValueError:return _error()
    if len(parts)<2:return _error()
    exe=parts.pop(0).replace('\\','/')
    python=Path(sys.executable)
    if python.name.casefold()=='pythonw.exe':python=python.with_name('python.exe')
    if exe.rsplit('/',1)[-1].casefold() not in ('python','python.exe','python3','python3.exe'):return _error()
    if parts[0]=='-m':
        if len(parts)<2:return _error()
        module=parts[1];parts=parts[2:];script=module.replace('.','/')+'.py'
    else:script=parts.pop(0).replace('\\','/').removeprefix('./')
    if script not in SCRIPTS or (SCRIPTS[script] is not None and (not parts or parts[0] not in SCRIPTS[script])):return _error()
    if any(x in ('-c','--install-tools') for x in parts):return _error()
    try:
        result=subprocess.run([str(python),str(c.ROOT/script),*parts],cwd=c.ROOT,shell=False,
                              capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
        return json.dumps({'output':result.stdout or result.stderr,'exit_code':result.returncode},ensure_ascii=False)
    except (OSError,subprocess.TimeoutExpired):
        return json.dumps({'error':'Workflow command interrupted; reconcile its saved result before retry.','code':'workflow_command_interrupted'})


def intercept(name,args):
    if name=='terminal':return safe_terminal(args)
    if name in ('patch','write_file'):
        if name=='patch':return _error()  # Planning uses one explicit write_file, never multi-file patch payloads.
        value=args.get('path') or args.get('file_path')
        if not value or (name=='patch' and args.get('mode','replace')!='replace'):return _error()
        file=Path(value);file=file if file.is_absolute() else c.ROOT/file
        file=file.resolve()
        if not file.is_relative_to(c.PROJECTS.resolve()) or len(file.relative_to(c.PROJECTS.resolve()).parts)!=2:return _error()
        if not (file.name in ('plan.json','semantic-review.json') or re.fullmatch(r'(?:speech|audio-text|script-draft)[A-Za-z0-9_-]*\.txt',file.name)):return _error()
        if file.name=='plan.json':
            state=file.with_name('state.json')
            try:
                if state.exists() and (c.read(state).get('approval') or c.read(state).get('script_approval')):return _error()
            except (OSError,ValueError):return _error()
        return None
    if name=='read_file':
        file=Path(args.get('path') or args.get('file_path') or '')
        if file.name.casefold().startswith('.env') or file.name.casefold() in ('config.yaml','config.yml','cookies','login data'):return _error()
        return None
    if name in READ_TOOLS or name in ('horror_download_asset','horror_flow_advance','horror_browser_operation'):return None
    if name.startswith('mcp_playwright_'):
        if 'run_code' in name:return _error()
        if name.endswith('browser_evaluate'):
            code=str(args.get('function',''))
            if re.search(r'document\s*\.\s*cookie|toDataURL|\bfetch\s*\(|createElement',code):return _error()
        return None
    # An explicit allowlist also covers indirect execution tools and delegates.
    return _error()


def apply(source):
    file=Path(source)/'model_tools.py';text=file.read_text(encoding='utf-8')
    marker='# Horror Studio: production records have a single controlled writer.'
    if marker not in text:
        start=text.index('def handle_function_call(');head=text[:start];body=text[start:]
        anchor='    _tool_original_args = dict(function_args)'
        if body.count(anchor)!=1:raise RuntimeError('Pinned tool dispatcher changed; production guard was not installed.')
        inserted='''    # Horror Studio: production records have a single controlled writer.
    from runtime.production_tools import intercept as protect_production_tool
    protected_result = protect_production_tool(function_name, function_args)
    if protected_result is not None:
        return protected_result

'''+anchor
        file.write_text(head+body.replace(anchor,inserted,1),encoding='utf-8')
    return {'production_record_guard':True}
