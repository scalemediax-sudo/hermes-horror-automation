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
    from runtime.quiet_telegram import configure as configure_production
    configure_production(cfg)
    bash=configure(cfg,read_env(ROOT/'.env').get('HERMES_GIT_BASH_PATH'))
    patch_runtime(ROOT/'.local/runtime/hermes-agent')
    from runtime.gallery_patch import apply as patch_gallery
    from runtime.workflow_integrity import apply as patch_workflow
    patch_gallery(ROOT/'.local/runtime/hermes-agent')
    patch_workflow(ROOT/'.local/runtime/hermes-agent')
    from runtime.production_tools import apply as patch_production_tools
    patch_production_tools(ROOT/'.local/runtime/hermes-agent')
    from runtime.run_lifecycle import apply as patch_lifecycle
    patch_lifecycle(ROOT/'.local/runtime/hermes-agent')
    tmp=file.with_suffix('.yaml.tmp');tmp.write_text(yaml.safe_dump(cfg,sort_keys=False,allow_unicode=True),encoding='utf-8');tmp.replace(file)
    if bash:write_env(home/'.env',{'HERMES_GIT_BASH_PATH':bash})
    target=home/'skills/horror-studio/SKILL.md';target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(ROOT/'skills/horror-studio/SKILL.md',target)
    from runtime.asset_evidence import write_instruction_manifest
    write_instruction_manifest(ROOT/'skills/horror-studio/SKILL.md',target,home/'instruction-manifest.json')
    # The installed skill can drift when a prior run writes its own workaround.
    # Reinstall the source skill, and reinforce precedence without deleting chats.
    soul=home/'SOUL.md'
    text=soul.read_text(encoding='utf-8') if soul.exists() else ''
    marker='\n## Authoritative browser recovery\n'
    policy=('Read the installed horror-studio skill before the next browser action. '
            'Its browser-call recovery supersedes earlier chat advice or self-written workaround notes. '
            'Never submit Flow generations through JavaScript .click(), dispatchEvent, force or disabled-control modification. '
            'Refs can be frame-scoped such as f1e393; use the exact snapshot ref. '
            'HTTP 200 and a click invocation do not prove a job was accepted. '
            'No API-key/credit diagnosis without explicit current provider evidence. '
            'If generation has no job ID/output or explicit error, its submission is unconfirmed; keep the cause unknown.\n')
    if marker not in text:soul.write_text(text.rstrip()+marker+policy,encoding='utf-8')
    mouse_marker='\n## Supported Flow mouse recovery\n'
    text=soul.read_text(encoding='utf-8')
    if mouse_marker not in text:
        soul.write_text(text.rstrip()+mouse_marker+
            'For a locator click timeout, follow docs/flow-click-recovery.md once instead of repeating the same failed click. '
            'Use registered browser_mouse_click_xy only with a fresh screenshot, verified enabled/unobstructed target, exact viewport coordinates and no pending/ambiguous submission. '
            'No JavaScript or forced clicks. Verify actual job acceptance afterward; do not reset projects or duplicate generations.\n',encoding='utf-8')
    original_marker='\n## Original visual pipeline and batch dispatch\n'
    text=soul.read_text(encoding='utf-8')
    if original_marker not in text:
        soul.write_text(text.rstrip()+original_marker+
            'Before media generation read docs/original-workflow.md and preserve prompts/original/style_reference.md. '
            'Use character sheets, empty background plates, then scene openings with actual saved reference tags/attachments. '
            'Require a saved full plan and runtime/visual_prompts.py compilation. Use submission_queue.py next work packets, '
            'record current attachment evidence, reserve then submit/accept. If another job is eligible, wait only the five-second spacing, not image completion. '
            'No anime/multi-panel redesign, no generic action paragraph as a still, and no background music for image compositing.\n',encoding='utf-8')
    print(json.dumps({'configured':True,'gateway_restarted':False,'next':'Restart only when idle, then use the updated browser recovery instructions.'}))


if __name__=='__main__':
    try:apply()
    except (RuntimeError,ValueError,OSError) as error:
        print(str(error) if isinstance(error,RuntimeError) else 'Recovery configuration could not be saved. Inspect local setup; no gateway restarted.',file=sys.stderr)
        sys.exit(1)
