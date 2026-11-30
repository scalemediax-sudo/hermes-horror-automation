"""Apply shell and browser-call recovery settings to this clone, without restarting it."""
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def apply():
    import yaml
    from runtime.settings import read_env,write_env
    from runtime.windows_shell import configure
    from runtime.patches import apply as patch_runtime
    home=ROOT/'.local/hermes-home';file=home/'config.yaml'
    if not file.is_file():raise RuntimeError('Complete onboarding first; new installs receive these defaults automatically.')
    cfg=yaml.safe_load(file.read_text(encoding='utf-8')) or {}
    bash=configure(cfg,read_env(ROOT/'.env').get('HERMES_GIT_BASH_PATH'))
    patch_runtime(ROOT/'.local/runtime/hermes-agent')
    tmp=file.with_suffix('.yaml.tmp');tmp.write_text(yaml.safe_dump(cfg,sort_keys=False,allow_unicode=True),encoding='utf-8');tmp.replace(file)
    if bash:write_env(home/'.env',{'HERMES_GIT_BASH_PATH':bash})
    target=home/'skills/horror-studio/SKILL.md';target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(ROOT/'skills/horror-studio/SKILL.md',target)
    print(json.dumps({'configured':True,'gateway_restarted':False,'next':'Restart only when idle, then use the updated browser recovery instructions.'}))


if __name__=='__main__':
    try:apply()
    except (RuntimeError,ValueError,OSError) as error:
        print(str(error) if isinstance(error,RuntimeError) else 'Recovery configuration could not be saved. Inspect local setup; no gateway restarted.',file=sys.stderr)
        sys.exit(1)
