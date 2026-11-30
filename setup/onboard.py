"""Windows-first, resumable installer. Never reads or changes another profile."""
import argparse
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time
import venv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime.settings import LOCAL, read_env, write_env


def run(args, cwd=None, env=None):
    result = subprocess.run([str(a) for a in args], cwd=cwd, env=env)
    if result.returncode:
        raise RuntimeError('Dependency command failed. Resolve its installer message and rerun onboarding.')


def paths():
    source = LOCAL/'runtime/hermes-agent'
    return source, source/'venv/Scripts/python.exe', LOCAL/'hermes-home'


def prerequisites():
    return {'python_supported':(3,11) <= sys.version_info[:2] < (3,14),
            **{tool:bool(shutil.which(tool)) for tool in ['git','node','npm','ffmpeg','ffprobe']}}


def install():
    if os.name != 'nt':
        raise RuntimeError('This release supports native Windows. Use Windows PowerShell rather than WSL.')
    checks = prerequisites()
    if not all(checks.values()):
        print(json.dumps(checks, indent=2))
        raise RuntimeError('Missing prerequisite. Run onboard.ps1 to install the missing tools.')
    pins = json.loads((ROOT/'versions.json').read_text())
    source, python, home = paths()
    from runtime.bootstrap_tls import dependency_environment
    download_env=dependency_environment(source/'venv',LOCAL)
    source.parent.mkdir(parents=True, exist_ok=True)
    if not source.exists():
        run(['git','clone','--filter=blob:none','--no-checkout',pins['hermes_repository'],source],env=download_env)
        run(['git','checkout','--detach',pins['hermes_commit']], cwd=source,env=download_env)
    else:
        revision = subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()
        if revision != pins['hermes_commit']:
            raise RuntimeError('Existing private runtime has a different revision. Do not overwrite it; review versions.json and migrate explicitly.')
    if not python.exists():
        venv.EnvBuilder(with_pip=True).create(source/'venv')
    download_env=dependency_environment(source/'venv',LOCAL)
    marker = LOCAL/'dependencies-installed.json'
    desired = {'hermes_commit':pins['hermes_commit'],'playwright_mcp':pins['playwright_mcp'],'installer_revision':1}
    if not marker.exists() or json.loads(marker.read_text()) != desired:
        run([python,'-m','pip','install','-e',str(source)+'[mcp]',
             'python-telegram-bot[webhooks]==22.6','pywin32==311'],env=download_env)
        npm_cli = Path(shutil.which('npm')).parent/'node_modules/npm/bin/npm-cli.js'
        if not npm_cli.is_file():
            raise RuntimeError('npm CLI script not found beside Node. Install official Node.js LTS and rerun.')
        run([shutil.which('node'),npm_cli,'install','--prefix',str(LOCAL/'tools'),
             '@playwright/mcp@'+pins['playwright_mcp'],'--no-audit','--no-fund'],env=download_env)
        marker.write_text(json.dumps(desired,indent=2)+'\n')
    run([python,ROOT/'runtime/manage.py','configure'])
    print('Hermes dependencies and isolated profile installed. Continue the onboarding steps in docs/onboarding.md.')


def owner_from_update(update, code):
    message = update.get('message') or {}
    chat = message.get('chat') or {}
    sender = message.get('from') or {}
    if chat.get('type') != 'private' or sender.get('is_bot'):
        return None
    if message.get('text','').strip() != '/start '+code:
        return None
    if str(chat.get('id')) != str(sender.get('id')):
        return None
    return str(sender['id'])


def pair():
    from runtime.telegram_api import Telegram
    source, python, home = paths()
    from runtime.settings import credentials
    values = credentials()
    from runtime.manage import configure_tls
    configure_tls(home)
    if values.get('TELEGRAM_ALLOWED_USERS','').isdigit():
        print('Telegram owner is already bound. No new account access granted.')
        return
    from runtime.manage import live_process
    if live_process(home):
        raise RuntimeError('Stop the student gateway before first owner binding; do not run two Telegram pollers.')
    api = Telegram(values.get('TELEGRAM_BOT_TOKEN'))
    identity = api.call('getMe')
    if api.call('getWebhookInfo').get('url'):
        raise RuntimeError('This bot has a webhook. Use a dedicated new bot; onboarding will not delete another application’s webhook.')
    code = secrets.token_urlsafe(24)
    print('Open this one-time link in YOUR Telegram account:')
    print('https://t.me/'+identity['username']+'?start='+code, flush=True)
    print('Waiting up to two minutes. This is owner binding, not another API key.', flush=True)
    deadline = time.monotonic()+120
    offset = None
    while time.monotonic() < deadline:
        data = {'timeout':'10','allowed_updates':'["message"]'}
        if offset is not None: data['offset'] = str(offset)
        for update in api.call('getUpdates',data):
            offset = update['update_id']+1
            owner = owner_from_update(update,code)
            if owner:
                write_env(home/'.env',{'TELEGRAM_ALLOWED_USERS':owner,'TELEGRAM_HOME_CHANNEL':owner})
                print('Telegram owner bound. No other Telegram users are authorized.')
                return
    raise RuntimeError('Owner binding expired. Run pair again and use the newly printed link.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['install','check','pair'])
    try:
        command = parser.parse_args().command
        if command == 'install': install()
        elif command == 'pair': pair()
        else: print(json.dumps(prerequisites(),indent=2))
    except (RuntimeError,ValueError,OSError,subprocess.SubprocessError) as error:
        # Never print HTTP exceptions / URLs that could contain a bot token.
        print('ONBOARDING: '+str(error) if isinstance(error,(RuntimeError,ValueError)) else 'ONBOARDING: dependency/file operation failed; inspect the local setup step.',file=sys.stderr)
        sys.exit(1)
