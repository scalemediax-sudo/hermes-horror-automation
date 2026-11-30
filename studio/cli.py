import argparse
import hashlib
import json
import platform
import re
import shutil
import sys
import uuid
from pathlib import Path
from . import core as c


def parser():
    p = argparse.ArgumentParser(description='Hermes Horror Automation: project tools, scene gallery and source-preserving editing.')
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('doctor')
    setup = sub.add_parser('setup'); setup.add_argument('--install-tools', action='store_true')
    intro = sub.add_parser('intro'); intro.add_argument('--file', required=True)
    browser = sub.add_parser('browser-check'); browser.add_argument('--service', choices=c.DOMAINS, required=True); browser.add_argument('--url', required=True); browser.add_argument('--evidence', required=True)
    voices = sub.add_parser('voices'); voices.add_argument('--import-file')
    sub.add_parser('onboarding-status')
    new = sub.add_parser('new'); new.add_argument('--title', required=True); new.add_argument('--duration', type=int)
    new.add_argument('--source', choices=('supplied','scratch'), default='scratch')
    new.add_argument('--request-id')
    resume=sub.add_parser('resume');resume.add_argument('--project',required=True)
    for name in ('status', 'validate', 'preflight', 'accept-script', 'gallery-prepare', 'gallery-send', 'gallery-decision', 'replacement-batch', 'asset', 'choose-voice', 'review-take', 'select', 'audio', 'ready', 'edit', 'motion-prompt'):
        sp = sub.add_parser(name); sp.add_argument('--project', '--plan', help='Plan path or project directory; defaults to the saved current project')
        if name in ('status', 'validate', 'preflight'):
            sp.add_argument('--json', action='store_true', help=argparse.SUPPRESS)
        if name == 'accept-script': sp.add_argument('--source', choices=('supplied','option-a','option-b'), required=True)
        if name == 'gallery-decision':
            sp.add_argument('--text', required=True); sp.add_argument('--chat-id', required=True)
        if name == 'replacement-batch':
            sp.add_argument('--scene', type=int, required=True); sp.add_argument('--batch', required=True)
        if name == 'asset':
            sp.add_argument('--id', required=True); sp.add_argument('--file', required=True); sp.add_argument('--source-url', required=True)
            sp.add_argument('--source-width',type=int); sp.add_argument('--source-height',type=int)
            sp.add_argument('--evidence',help='Original-download, job and exact-file binding JSON; no visual-quality review required')
        if name == 'choose-voice':
            sp.add_argument('--speaker', required=True); sp.add_argument('--provider', choices=c.PROVIDERS, required=True); sp.add_argument('--voice-id', required=True)
        if name in ('review-take', 'select', 'audio', 'motion-prompt'): sp.add_argument('--scene', type=int, required=True)
        if name in ('review-take', 'select'):
            sp.add_argument('--batch', required=True); sp.add_argument('--take', type=int, choices=range(1, 5), required=True)
        if name == 'review-take':
            sp.add_argument('--url', required=True); sp.add_argument('--verdict', choices=('pass', 'reject'), required=True)
            sp.add_argument('--reviewed-by', choices=('agent', 'user'), required=True); sp.add_argument('--observations', required=True)
            sp.add_argument('--full-playback', action='store_true'); sp.add_argument('--native-sync-verified', action='store_true')
            sp.add_argument('--speech-only-verified', action='store_true')
        if name in ('select', 'audio'): sp.add_argument('--file', required=True)
        if name == 'audio':
            sp.add_argument('--text-file', required=True); sp.add_argument('--voice-id', required=True); sp.add_argument('--provider', choices=c.PROVIDERS, required=True)
            sp.add_argument('--verified-by', choices=('agent', 'user'), required=True); sp.add_argument('--evidence', required=True)
    return p


def emit(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def doctor():
    versions = {}
    for name in ('ffmpeg', 'ffprobe'):
        tool = c.binary(name)
        versions[name] = c.execute([tool, '-version']).stdout.splitlines()[0] if tool else None
    c.LOCAL.mkdir(exist_ok=True)
    probe = c.LOCAL / '.write-probe'
    probe.write_text('ok', encoding='utf-8'); probe.unlink()
    return {'python': platform.python_version(), 'python_supported': (3,11) <= sys.version_info[:2] < (3,14), 'local_files_writable': True,
            'tools': versions, 'node_available': bool(shutil.which('node')), 'browser_access': 'Agent must verify through host browser tools; process detection cannot prove access.', 'required_keys':['NVIDIA_API_KEY','TELEGRAM_BOT_TOKEN']}


def main():
    args = parser().parse_args()
    try:
        c.need(sys.version_info >= (3, 10), 'Python 3.10 or later required')
        command = args.command
        if command in ('doctor', 'setup'):
            if command == 'setup':
                c.LOCAL.mkdir(exist_ok=True); c.PROJECTS.mkdir(exist_ok=True)
                if not (c.LOCAL/'config.json').exists(): c.save(c.LOCAL/'config.json', c.config())
                if args.install_tools and not all(c.binary(n) for n in ('ffmpeg', 'ffprobe')):
                    if platform.system() == 'Windows' and shutil.which('winget'):
                        # No silent agreement acceptance or elevation flags.
                        c.execute(['winget', 'install', '--id', 'Gyan.FFmpeg', '--exact', '--source', 'winget'])
                    elif platform.system() == 'Darwin' and shutil.which('brew'):
                        c.execute(['brew', 'install', 'ffmpeg'])
                    else:
                        print('Install FFmpeg/FFprobe through your official OS package manager, then run doctor.', file=sys.stderr)
            result = doctor(); emit(result)
            if not all(result['tools'].values()): raise ValueError('FFmpeg/FFprobe unavailable on current PATH; restart terminal after installation if necessary')
            return
        if command == 'intro':
            src = Path(args.file).expanduser().resolve()
            _, _, duration = c.media(src, 'video'); c.media(src, 'audio')
            c.need(4.99 <= duration <= 6.01, 'Intro must be 5–6 seconds with audio')
            out = c.LOCAL/'intro'/f'intro-{c.digest(src)[:12]}{src.suffix.lower()}'
            out.parent.mkdir(parents=True, exist_ok=True)
            if not out.exists(): shutil.copy2(src, out)
            cfg = c.config(); cfg['intro'] = {'file': out.relative_to(c.LOCAL).as_posix(), 'sha256': c.digest(out), 'duration_seconds': duration}
            c.save(c.LOCAL/'config.json', cfg); emit(cfg['intro']); return
        if command == 'browser-check':
            c.valid_url(args.url, args.service); c.text(args.evidence, 'browser evidence')
            cfg = c.config(); cfg.setdefault('browser', {})[args.service] = {'url': args.url, 'evidence': args.evidence, 'observed_at': c.now()}
            c.save(c.LOCAL/'config.json', cfg); emit({'recorded': args.service, 'note': 'Agent attestation; not a terminal browser-access test'}); return
        if command == 'voices':
            cfg = c.config()
            if args.import_file:
                inventory = c.read(args.import_file)
                provider = inventory.get('provider')
                c.need(provider in c.PROVIDERS and c.recent(inventory.get('observed_at')), 'Unknown provider or stale voice inventory')
                c.text(inventory.get('account_scope'), 'account_scope')
                c.need(type(inventory.get('partial')) is bool, 'partial must be true or false')
                items = inventory.get('voices')
                c.need(isinstance(items, list) and items, 'Voice inventory must contain actual UI choices')
                ids = set()
                for item in items:
                    c.text(item.get('id'), 'voice id'); c.text(item.get('name'), 'voice name')
                    c.need(item['id'] not in ids, 'Duplicate voice id'); ids.add(item['id'])
                cfg.setdefault('voices', {})[provider] = inventory
                c.save(c.LOCAL/'config.json', cfg)
            emit(cfg.get('voices', {})); return
        if command == 'onboarding-status':
            errors = c.onboarding_errors(); emit({'ready': not errors, 'blockers': errors})
            c.need(not errors, 'Onboarding incomplete'); return
        if command == 'new':
            duration = None if args.source == 'supplied' else args.duration
            c.need(args.source == 'supplied' or (duration is not None and 15 <= duration <= 3600), 'For a scratch story, ask duration first and pass --duration in seconds')
            slug = re.sub(r'[^a-z0-9]+', '-', args.title.lower()).strip('-')[:45] or 'hindi-horror'
            folder = c.PROJECTS/f'{slug}-{uuid.uuid4().hex[:8]}'
            folder.mkdir(parents=True)
            plan = {'format': 'antigravity.horror.v1', 'title': args.title, 'target_seconds': duration, 'script_source':args.source,
                    'script_options': [], 'script': [], 'characters': [], 'backgrounds': [], 'scenes': []}
            c.save(folder/'plan.json', plan); c.save(folder/'state.json', {'created_at': c.now()})
            from runtime.run_lifecycle import bind_new_project
            bind_new_project(folder/'plan.json',args.request_id)
            emit({'project': str(folder/'plan.json'), 'next': 'Ask for supplied script or write two complete options, obtain choice/approval, then fill the plan.'}); return
        if command=='resume':
            from runtime.run_lifecycle import resume_project
            selected=Path(args.project)
            if not selected.is_absolute():selected=c.ROOT/selected
            if selected.is_dir():selected=selected/'plan.json'
            resume_project(selected);emit({'resumed_project':str(selected),'new_generation':False});return
        project_file = args.project or c.config().get('current_project')
        c.need(project_file, 'No current project. Create a project with new or pass --project.')
        project_file = Path(project_file).expanduser()
        if not project_file.is_absolute():
            if len(project_file.parts) == 1 and project_file.name != 'plan.json':
                project_file = c.PROJECTS / project_file
            else:
                project_file = c.ROOT / project_file
        if project_file.is_dir(): project_file = project_file / 'plan.json'
        path, plan, state = c.project(project_file)
        if command not in ('status','validate','preflight'):
            from runtime.run_lifecycle import require_active
            require_active(path)
        if command == 'status':
            try: c.ready(path, plan, state); next_step = 'Ready to edit or inspect saved delivery'
            except (ValueError, KeyError, TypeError) as error: next_step = str(error)
            emit({'project': str(path), 'next': next_step, 'approval_current': state.get('approval', {}).get('plan_sha256') == c.plan_hash(plan), 'delivery': state.get('delivery')}); return
        c.validate(plan)
        if command == 'validate': emit({'valid': True, 'scenes': len(plan['scenes']), 'semantic_review': 'Agent must check Hindi/action/continuity before approval'}); return
        if command == 'preflight':
            emit({'project': str(path), 'target_seconds': plan['target_seconds'],
                  'approval_current': state.get('approval', {}).get('plan_sha256') == c.plan_hash(plan),
                  'onboarding_blockers': c.onboarding_errors()}); return
        if command == 'accept-script':
            c.accept_plan(plan,state,args.source)
            c.update(path, state); emit({'accepted_script':args.source}); return
        c.approved(plan, state)
        current = c.plan_hash(plan)
        if command.startswith('gallery-'):
            from . import gallery
            if command == 'gallery-prepare': emit(gallery.prepare(path, plan, state)); return
            from runtime.settings import credentials
            secrets = credentials(); owner = secrets.get('TELEGRAM_ALLOWED_USERS','')
            c.need(owner.isdigit(), 'Bind the single Telegram owner in onboarding first')
            if command == 'gallery-decision':
                emit(gallery.decide(path, plan, state, args.text, actor=args.chat_id, owner=owner)); return
            from runtime.telegram_api import Telegram
            emit(gallery.send(path, plan, state, Telegram(secrets.get('TELEGRAM_BOT_TOKEN')), owner)); return
        if command in ('motion-prompt','review-take','select','replacement-batch'):
            from .gallery import require_continue
            require_continue(path, plan, state)
        if command == 'replacement-batch':
            from runtime.settings import credentials
            c.line_for(plan,args.scene); c.text(args.batch,'batch id')
            limit=int(credentials().get('MAX_REPLACEMENT_BATCHES','1'))
            c.need(0 <= limit <= 5,'MAX_REPLACEMENT_BATCHES must be 0–5')
            batches=state.setdefault('replacement_batches',{}).setdefault(str(args.scene),[])
            if args.batch not in batches:
                c.need(len(batches)<limit,'Automatic replacement budget reached; report the failed scene without a permission loop')
                batches.append(args.batch);c.update(path,state)
            emit({'recorded_replacement_batch':args.batch});return
        if command == 'motion-prompt':
            line, scene = c.line_for(plan, args.scene)
            print(scene['motion_prompt']); return
        if command == 'asset':
            ids = {x['id'] for x in plan['characters']+plan['backgrounds']} | {f'opening-{s["scene"]:03}' for s in plan['scenes']}
            c.need(args.id in ids, 'Unknown asset id')
            c.valid_url(args.source_url, 'flow')
            c.need(Path(args.file).suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp'), 'Reference/opening assets must be still PNG/JPG/WebP images')
            from runtime.media_files import validate_image_download
            validate_image_download(args.file)
            # Validate still image decoding through FFprobe, without retaining private source metadata.
            info = c.probe(args.file)
            c.need(any(s['codec_type'] == 'video' and s.get('width', 0) > 0 for s in info['streams']), 'Image file is not readable')
            c.need((args.source_width is None)==(args.source_height is None),'Provide both original source dimensions together')
            if args.source_width is not None:
                c.need(args.source_width>0 and args.source_height>0,'Original source dimensions must be positive')
                image=next(s for s in info['streams'] if s['codec_type']=='video')
                c.need((image['width'],image['height'])==(args.source_width,args.source_height),
                       'Downloaded dimensions differ from the observed original. Do not register a scaled preview, browser screenshot or guessed crop; save the original image.')
            count = json.loads(c.execute([c.binary('ffprobe'), '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_frames', '-of', 'json', args.file]).stdout)
            c.need(count['streams'][0].get('nb_read_frames') == '1', 'Opening/reference asset must be one still frame, not an animation')
            provenance={'status':'unverified'}
            from runtime.operation_store import queue_file, active_revision
            ledger_file=queue_file(path.parent,active_revision(path.parent))
            controller_asset=ledger_file.exists() and c.read(ledger_file).get('jobs',{}).get(args.id,{}).get('controller') is True
            c.need(args.evidence,'Every image asset requires --evidence binding the original download, accepted provider job and exact file; this is a technical check, not visual review')
            if args.evidence:
                from runtime.asset_evidence import verify_asset
                compiled=c.read(path.parent/'visual-prompts.json')
                c.need(compiled.get('plan_sha256')==current,'Recompile prompts before importing asset evidence')
                packet=compiled['images'][args.id]
                expected={'asset_id':args.id,'prompt_sha256':c.plan_hash(packet),
                          'dependencies':{key:state['assets'][key]['sha256'] for key in packet.get('references',[])}}
                c.need(ledger_file.exists(),'Reserve and record actual job acceptance before importing an image')
                job=c.read(ledger_file).get('jobs',{}).get(args.id,{})
                c.need(job.get('status')=='accepted' and job.get('receipt'),'Import only the accepted job for this asset')
                c.need(job.get('plan_sha256')==current and job.get('prompt_sha256')==expected['prompt_sha256'] and job.get('dependencies')==expected['dependencies'],
                       'Accepted job plan, prompt or reference hashes changed; reconcile the original job before importing')
                from urllib.parse import urlparse
                source_path=urlparse(args.source_url).path
                project_match=re.search(r'/project/([A-Za-z0-9_-]+)(?:/|$)',source_path)
                media_match=re.search(r'/edit/([A-Za-z0-9_-]+)(?:/|$)',source_path)
                source_media=media_match[1] if media_match else job.get('provider_media_id')
                c.need(project_match and source_media,'Bind the selected original with its project and exact media URL or observed job output ID')
                if job.get('provider_media_id'):
                    c.need(job['provider_media_id']==source_media,'Selected download identity differs from the accepted job output')
                context_file=path.parent/'browser-context.json'
                if context_file.exists():
                    c.need(c.read(context_file).get('project_id')==project_match[1],'Selected download belongs to another Flow project')
                expected.update(provider_project_id=project_match[1],submission_receipt=job['receipt'],provider_media_id=source_media)
                if controller_asset:
                    job=c.read(ledger_file)['jobs'][args.id]
                    context=c.read(path.parent/'browser-context.json')
                    c.need(job.get('status')=='accepted' and job.get('provider_media_id'),'Inspect the accepted job and bind its output before importing')
                    expected.update(provider_project_id=context['project_id'],submission_receipt=job['receipt'],provider_media_id=job['provider_media_id'])
                proof=verify_asset(Path(args.file),expected,c.read(args.evidence))
                c.need(proof['ready'],'; '.join(proof['errors']))
                provenance=proof['provenance']
            item = c.import_file(path, args.file, 'assets', args.id)
            item.update(plan_sha256=current, source_url=args.source_url)
            item['provenance']=provenance
            if provenance['status']=='verified-original':item['provider_asset_id']=provenance['provider_media_id']
            state.setdefault('assets', {})[args.id] = item
        elif command == 'choose-voice':
            c.need(args.speaker in {r['speaker'] for r in plan['script']}, 'Unknown script speaker')
            inv = c.config().get('voices', {}).get(args.provider, {})
            c.need(c.recent(inv.get('observed_at')), 'Refresh voice inventory before selection')
            voice = next((v for v in inv.get('voices', []) if v['id'] == args.voice_id), None)
            c.need(voice, 'Voice is not in the observed account inventory')
            item = {'provider': args.provider, 'id': args.voice_id, 'name': voice['name'], 'plan_sha256': current, 'chosen_at': c.now()}
            state.setdefault('voices', {})[args.speaker] = item
        elif command == 'review-take':
            c.line_for(plan, args.scene); c.valid_url(args.url, 'vibes'); c.text(args.batch, 'batch')
            c.need(args.full_playback, 'Full playback review required; a thumbnail or sampled screenshot is insufficient')
            observations = c.read(args.observations)
            for key in ('start', 'middle', 'end', 'motion', 'speech', 'continuity'):
                c.text(observations.get(key), f'review observation {key}')
            if args.native_sync_verified: c.need(plan['scenes'][args.scene-1]['audio_mode'] == 'native', 'Native sync flag only applies to native dialogue')
            item = {'url': args.url, 'verdict': args.verdict, 'reviewed_by': args.reviewed_by, 'full_playback': True,
                    'observations': observations, 'native_sync_verified': args.native_sync_verified,
                    'speech_only_verified': args.speech_only_verified, 'input_sha256': c.input_fingerprint(path, plan, state, args.scene), 'plan_sha256': current, 'at': c.now()}
            state.setdefault('reviews', {}).setdefault(str(args.scene), {}).setdefault(args.batch, {})[str(args.take)] = item
        elif command == 'select':
            c.line_for(plan, args.scene)
            reviews = state.get('reviews', {}).get(str(args.scene), {}).get(args.batch, {})
            c.need(set(reviews) == {'1', '2', '3', '4'} and all(r.get('plan_sha256') == current for r in reviews.values()), 'Review all four current alternatives first')
            inputs = c.input_fingerprint(path, plan, state, args.scene)
            c.need(all(r.get('input_sha256') == inputs for r in reviews.values()), 'Take reviews are stale after an input image change')
            selected = reviews[str(args.take)]; c.need(selected['verdict'] == 'pass', 'Cannot select a rejected take')
            c.need(len({r['url'] for r in reviews.values()}) == 4, 'Four reviews must refer to four distinct takes')
            c.media(args.file, 'video')
            item = c.import_file(path, args.file, 'videos', f'scene-{args.scene:03}-take-{args.take}')
            item.update(batch=args.batch, take=args.take, source_url=selected['url'], review_sha256=c.plan_hash(selected), plan_sha256=current)
            state.setdefault('selections', {})[str(args.scene)] = item
        elif command == 'audio':
            line, scene = c.line_for(plan, args.scene)
            c.need(scene['audio_mode'] != 'native', 'Native character dialogue must stay with the selected source video')
            supplied = Path(args.text_file).read_text(encoding='utf-8-sig').rstrip('\r\n')
            c.need(supplied == line['text'], 'Audio text must match the locked Hindi line exactly')
            voice = state.get('voices', {}).get(line['speaker'], {})
            c.need(voice.get('plan_sha256') == current and voice.get('provider') == args.provider and voice.get('id') == args.voice_id, 'Choose this exact provider/voice first')
            c.media(args.file, 'audio'); c.text(args.evidence, 'listening review evidence')
            item = c.import_file(path, args.file, 'audio', f'scene-{args.scene:03}')
            item.update(plan_sha256=current, voice=voice.copy(), text_sha256=hashlib.sha256(line['text'].encode()).hexdigest(), verified_by=args.verified_by, evidence=args.evidence)
            state.setdefault('audio', {})[str(args.scene)] = item
        elif command in ('ready', 'edit'):
            c.ready(path, plan, state)
            if command == 'ready': emit({'ready': True, 'scenes': len(plan['scenes'])}); return
            from .editor import render
            emit(render(path, plan, state)); return
        c.update(path, state); emit({'recorded': command, 'project': str(path)})
    except (RuntimeError, ValueError, KeyError, TypeError, OSError, json.JSONDecodeError) as error:
        print(f'ERROR: {error}', file=sys.stderr)
        sys.exit(1)
