"""Configure, start, stop and inspect only this clone's student Hermes profile."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import ssl
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from runtime.settings import LOCAL, read_env, write_env


def locations():
    source = LOCAL/'runtime/hermes-agent'
    return source, source/'venv', LOCAL/'hermes-home'


def configure(profile=None, browser=None):
    import yaml
    from runtime import browsers
    source, venv, home = locations()
    home.mkdir(parents=True, exist_ok=True)
    if not (ROOT/'.env').exists(): shutil.copy2(ROOT/'.env.example',ROOT/'.env')
    secrets = read_env(ROOT/'.env')
    missing = [k for k in ['NVIDIA_API_KEY','TELEGRAM_BOT_TOKEN'] if not secrets.get(k)]
    if missing:
        raise RuntimeError('Fill '+', '.join(missing)+' in the local .env, then rerun onboarding. Do not paste secrets into chat.')
    old_path = home/'config.yaml'
    old = yaml.safe_load(old_path.read_text()) or {} if old_path.exists() else {}
    student=old.get('student',{})
    installed=browsers.discover()
    selected=browser or secrets.get('BROWSER') or student.get('browser')
    if not selected and student.get('chrome_profile'):selected='chrome'  # Explicit choice from the earlier Chrome-only release.
    if not selected:
        print(json.dumps({'installed_browsers':installed,'count':len(installed)},ensure_ascii=False,indent=2))
        raise RuntimeError('Ask which browser to use, then rerun configure --browser ID. Do not select one without the student choice.')
    info=next((item for item in installed if item['id']==selected),None)
    if not info:raise RuntimeError('Selected browser is not installed. Ask the student to choose from the detected list; do not switch silently.')
    if not info['supported']:raise RuntimeError(info['reason'])
    profiles = browsers.profiles(info)
    prior_browser=student.get('browser') or ('chrome' if student.get('chrome_profile') else None)
    prior_profile=student.get('browser_profile') or student.get('chrome_profile')
    saved_profile=prior_profile if prior_browser==selected else None
    env_profile=secrets.get('BROWSER_PROFILE_DIRECTORY') if secrets.get('BROWSER')==selected and (not prior_browser or prior_browser==selected) else None
    chosen = profile or env_profile or (secrets.get('CHROME_PROFILE_DIRECTORY') if selected=='chrome' else None) or saved_profile
    if not chosen and len(profiles)==1: chosen=profiles[0]['directory']
    if not chosen:
        print(json.dumps({'browser':info['name'],'existing_profiles':profiles},ensure_ascii=False,indent=2))
        raise RuntimeError('Choose an existing profile in this browser, then rerun configure --browser ID --profile DIRECTORY. If none exists, open that browser normally once. No new automation profile will be created.')
    if chosen not in {p['directory'] for p in profiles}:
        raise RuntimeError('Selected profile is not in this browser. Choose from its detected profiles.')
    changed=bool(prior_browser and (prior_browser!=selected or prior_profile!=chosen))
    if changed and live_process(home):raise RuntimeError('Stop this clone\'s gateway before changing its browser/profile. The running connection was not changed.')
    node = shutil.which('node')
    mcp = LOCAL/'tools/node_modules/@playwright/mcp/cli.js'
    if not node or not mcp.is_file(): raise RuntimeError('Playwright MCP is missing. Rerun onboard.ps1.')
    (home/'skills/horror-studio/references').mkdir(parents=True,exist_ok=True)
    shutil.copy2(ROOT/'skills/horror-studio/SKILL.md',home/'skills/horror-studio/SKILL.md')
    from runtime.asset_evidence import write_instruction_manifest
    write_instruction_manifest(ROOT/'skills/horror-studio/SKILL.md',home/'skills/horror-studio/SKILL.md',home/'instruction-manifest.json')
    (home/'skills/horror-studio/references/workspace.json').write_text(json.dumps({'workspace':str(ROOT)},indent=2)+'\n')
    # Preserve profile-local owner binding and the authorized extension token.
    copied = {k:v for k,v in secrets.items() if v and k in ['NVIDIA_API_KEY','TELEGRAM_BOT_TOKEN','N8N_API_KEY','N8N_BASE_URL','MAX_REPLACEMENT_BATCHES']}
    old_env = read_env(home/'.env')
    if secrets.get('HERMES_FLOW_DOWNLOAD_DIR'):
        copied['HERMES_FLOW_DOWNLOAD_DIR']=secrets['HERMES_FLOW_DOWNLOAD_DIR']
    if changed:copied['PLAYWRIGHT_MCP_EXTENSION_TOKEN']=''
    # Extension tokens are entered only in this private profile, never imported
    # from root .env: a rerun after switching must not resurrect an old token.
    for key in ['TELEGRAM_ALLOWED_USERS']:
        if not old_env.get(key) and secrets.get(key): copied[key]=secrets[key]
    copied['GATEWAY_ALLOW_ALL_USERS']='false'
    write_env(home/'.env',copied)
    model = secrets.get('NVIDIA_MODEL') or json.loads((ROOT/'versions.json').read_text())['nvidia_model']
    config = old
    config.update(model={'default':model,'provider':'nvidia','supports_vision':True},
        terminal={'backend':'local','cwd':str(ROOT)},
        toolsets=['hermes-cli'],
        platform_toolsets={'cli':['terminal','file','skills','process','vision','mcp-playwright'],
                           'telegram':['terminal','file','skills','process','vision','mcp-playwright']},
        agent={'max_turns':60,'disabled_toolsets':[]},
        compression={'enabled':True,'threshold':0.40,'target_ratio':0.15,'protect_last_n':8,'protect_first_n':0},
        mcp_servers={'playwright':{'command':node,'args':[str(mcp),'--extension','--browser',selected,'--profile-dir-name',chosen,'--session-name','Horror Studio'],
                    'env':{'PLAYWRIGHT_MCP_EXTENSION_TOKEN':'${PLAYWRIGHT_MCP_EXTENSION_TOKEN}'},'timeout':60,'connect_timeout':30}},
        student={'workspace':str(ROOT),'browser':selected,'browser_profile':chosen})
    from runtime.quiet_telegram import configure as quiet_telegram, POLICY as telegram_policy
    quiet_telegram(config)
    from runtime.windows_shell import configure as configure_windows_shell
    bash=configure_windows_shell(config,secrets.get('HERMES_GIT_BASH_PATH'))
    if bash:write_env(home/'.env',{'HERMES_GIT_BASH_PATH':bash})
    old_path.write_text(yaml.safe_dump(config,sort_keys=False,allow_unicode=True),encoding='utf-8')
    write_env(ROOT/'.env',{'BROWSER':selected,'BROWSER_PROFILE_DIRECTORY':chosen})
    from runtime.patches import apply
    apply(source)
    soul = ('You operate this student’s horror-video workflow. Read skills/horror-studio/SKILL.md for onboarding, start, continue or regeneration. '
            'The workspace is '+str(ROOT)+'. Native Windows may use Git Bash syntax; it is not Linux. '
            'Use Playwright extension tools with the selected existing browser/profile; never switch browsers silently. No CDP/debug ports, cookie copying, custom WebSocket scripts or profile resets. '
            'Never print .env or secrets. No word-count/duration review and no per-shot approval. '
            'Only script intake/selection and scene gallery Continue/Regenerate are normal creative checkpoints. '
            'If a browser action fails, refresh snapshot once; if transport cooldown starts, stop repeated calls and checkpoint. '
            'Never claim a generation, download or visual/audio review happened without evidence. Resume saved projects without duplicating queued jobs.\n'
            +telegram_policy+'\n')
    (home/'SOUL.md').write_text(soul,encoding='utf-8')
    if changed:
        studio_config=LOCAL/'config.json'
        if studio_config.exists():
            cfg=json.loads(studio_config.read_text(encoding='utf-8'));cfg['browser']={};cfg['voices']={}
            studio_config.write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'configured':True,'profile_home':str(home),'browser':info['name'],'browser_profile':chosen,'browser_reauthorization_required':changed,'required_manual_keys':2,'credentials_printed':False}))


def configure_tls(home):
    if os.name != 'nt': return None
    import certifi
    pem = Path(certifi.where()).read_text(encoding='ascii')
    for certificate, encoding, trust in ssl.enum_certificates('ROOT'):
        if encoding=='x509_asn' and (trust is True or '1.3.6.1.5.5.7.3.1' in trust):
            pem+='\n'+ssl.DER_cert_to_PEM_cert(certificate)
    bundle=home/'cache/windows-ca.pem';bundle.parent.mkdir(parents=True,exist_ok=True);bundle.write_text(pem,encoding='ascii')
    os.environ['SSL_CERT_FILE']=str(bundle);os.environ['REQUESTS_CA_BUNDLE']=str(bundle)
    return bundle


def profile_env():
    source, venv, home = locations()
    # Do not inherit personal bots, open ACLs, backend overrides or other Hermes profiles.
    keep = {'PATH','PATHEXT','SYSTEMROOT','SYSTEMDRIVE','WINDIR','COMSPEC','TEMP','TMP',
            'USERPROFILE','USERNAME','USERDOMAIN','HOMEDRIVE','HOMEPATH','APPDATA','LOCALAPPDATA',
            'PROGRAMFILES','PROGRAMFILES(X86)','PROGRAMW6432','PROGRAMDATA','COMMONPROGRAMFILES',
            'COMMONPROGRAMFILES(X86)','COMMONPROGRAMW6432','PUBLIC','OS','NUMBER_OF_PROCESSORS',
            'PROCESSOR_ARCHITECTURE','PROCESSOR_IDENTIFIER','PROCESSOR_LEVEL','PROCESSOR_REVISION',
            'PSMODULEPATH','HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','NO_PROXY'}
    inherited={k:v for k,v in os.environ.items() if k.upper() in keep}
    values=read_env(home/'.env')
    allowed={'NVIDIA_API_KEY','TELEGRAM_BOT_TOKEN','TELEGRAM_ALLOWED_USERS',
             'PLAYWRIGHT_MCP_EXTENSION_TOKEN','N8N_API_KEY','N8N_BASE_URL','MAX_REPLACEMENT_BATCHES','HERMES_FLOW_DOWNLOAD_DIR'}
    safe={k:v for k,v in values.items() if k in allowed}
    if os.name=='nt':
        from runtime.windows_shell import find_git_bash
        safe['HERMES_GIT_BASH_PATH']=find_git_bash(read_env(ROOT/'.env').get('HERMES_GIT_BASH_PATH') or values.get('HERMES_GIT_BASH_PATH'))
    safe.update(TELEGRAM_HOME_CHANNEL=values.get('TELEGRAM_ALLOWED_USERS',''),
                GATEWAY_ALLOW_ALL_USERS='false',TELEGRAM_ALLOW_ALL_USERS='false',GATEWAY_ALLOWED_USERS='')
    # Upstream reloads this dotenv later with override=True; persist the same constraints.
    # This file belongs only to this clone. The student's editable root .env stays intact.
    temporary=home/'.env.sanitized.tmp';home.mkdir(parents=True,exist_ok=True)
    temporary.write_text('# Managed student runtime settings; edit the repository .env for credentials.\n'+
                         '\n'.join(k+'='+v for k,v in safe.items())+'\n',encoding='utf-8')
    temporary.replace(home/'.env')
    os.environ.clear();os.environ.update(inherited);os.environ.update(safe)
    os.environ['HERMES_HOME']=str(home)
    os.environ['VIRTUAL_ENV']=str(venv)
    os.environ['PYTHONPATH']=os.pathsep.join([str(source),str(ROOT),str(venv/'Lib/site-packages')])
    os.environ['PYTHONUTF8']='1';os.environ['HERMES_GATEWAY_DETACHED']='1'
    configure_tls(home)
    return source,venv,home


def live_process(home):
    import psutil
    file=home/'gateway_state.json'
    if not file.exists(): return None
    try:
        data=json.loads(file.read_text());p=psutil.Process(data['pid'])
        if p.environ().get('HERMES_HOME')!=str(home): return None
        return p
    except (ValueError,KeyError,psutil.NoSuchProcess,psutil.AccessDenied): return None


def health():
    import psutil
    source,venv,home=locations();p=live_process(home)
    data=json.loads((home/'gateway_state.json').read_text()) if p else {}
    try: browser=json.loads((home/'runtime-health.json').read_text())
    except (OSError,ValueError): browser={}
    return {'gateway_alive':bool(p),'telegram':data.get('platforms',{}).get('telegram',{}).get('state','not-running'),
            'browser_runtime_ready':bool(p and browser.get('pid')==p.pid and browser.get('required_browser_tools')),
            'browser_profile_configured':(home/'config.yaml').exists(),
            'ram_used_percent':psutil.virtual_memory().percent}


def start():
    if os.name!='nt': raise RuntimeError('This release supports native Windows.')
    source,venv,home=profile_env()
    values=read_env(home/'.env')
    if not values.get('TELEGRAM_ALLOWED_USERS','').isdigit():
        raise RuntimeError('Bind your Telegram owner first: run setup/onboard.py pair with the runtime Python.')
    if not values.get('PLAYWRIGHT_MCP_EXTENSION_TOKEN'):
        raise RuntimeError('Complete official Playwright extension consent in the selected browser/profile and save its token in the private profile .env first.')
    p=live_process(home)
    if p:
        status=health()
        if status['telegram']!='connected' or not status['browser_runtime_ready']:
            raise RuntimeError('The student gateway exists but is unhealthy. Inspect health/logs and repair it before restarting; no second poller started.')
        print(json.dumps({'already_running':True,'pid':p.pid,**status}));return
    sys.path.insert(0,str(source))
    from runtime.patches import apply
    apply(source)
    # Keep sys.executable/prefix inside the student venv, including lazy dependencies.
    pythonw=venv/'Scripts/pythonw.exe'
    if not pythonw.is_file():raise RuntimeError('pythonw is missing. Rerun onboarding to repair the runtime.')
    logfile=home/'logs/gateway-stdio.log';logfile.parent.mkdir(parents=True,exist_ok=True)
    flags=0x00000008|0x00000200|0x08000000|0x01000000
    (home/'runtime-health.json').unlink(missing_ok=True)
    with open(logfile,'ab',buffering=0) as stream:
        kwargs=dict(cwd=ROOT,env=dict(os.environ),stdin=subprocess.DEVNULL,stdout=stream,stderr=stream,close_fds=True)
        try:child=subprocess.Popen([str(pythonw),str(ROOT/'runtime/gateway_runtime.py')],creationflags=flags,**kwargs)
        except OSError:child=subprocess.Popen([str(pythonw),str(ROOT/'runtime/gateway_runtime.py')],creationflags=flags & ~0x01000000,**kwargs)
    deadline=time.monotonic()+45
    while time.monotonic()<deadline:
        if child.poll() is not None:raise RuntimeError('Gateway startup failed. Inspect .local/hermes-home/logs/gateway-stdio.log; do not fall back to a browser-less gateway.')
        status=health()
        if status['gateway_alive'] and status['telegram']=='connected' and status['browser_runtime_ready']:
            print(json.dumps({'started':True,'pid':child.pid,**status}));return
        time.sleep(1)
    raise RuntimeError('Gateway started but is not fully ready yet. Run health; resolve the reported connection before production.')


def stop():
    source,venv,home=locations();p=live_process(home)
    if not p:print(json.dumps({'stopped':True,'already_stopped':True}));return
    state=json.loads((home/'gateway_state.json').read_text())
    if state.get('active_agents',0):raise RuntimeError('An agent is active. Cancel the current task in Telegram before stopping.')
    p.terminate();p.wait(timeout=10)
    print(json.dumps({'stopped':True,'pid':p.pid}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['configure','start','stop','health','profiles','browsers']);parser.add_argument('--profile');parser.add_argument('--browser')
    args=parser.parse_args()
    try:
        if args.command=='configure':configure(args.profile,args.browser)
        elif args.command in ('browsers','profiles'):
            from runtime import browsers
            found=browsers.discover()
            if args.command=='browsers':print(json.dumps({'count':len(found),'browsers':found},ensure_ascii=False,indent=2))
            else:
                info=next((b for b in found if b['id']==args.browser),None)
                if not info:raise RuntimeError('Run browsers, ask which one to use, then profiles --browser ID.')
                print(json.dumps(browsers.profiles(info),ensure_ascii=False,indent=2))
        elif args.command=='start':start()
        elif args.command=='stop':stop()
        else:print(json.dumps(health(),indent=2))
    except (RuntimeError,ValueError,OSError) as error:
        print('HERMES SETUP: '+str(error) if isinstance(error,(RuntimeError,ValueError)) else 'HERMES SETUP: file/process operation failed. Inspect the selected student profile.',file=sys.stderr);sys.exit(1)
