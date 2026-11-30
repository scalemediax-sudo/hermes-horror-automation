"""Source-preserving picture assembly, conservative speech cleanup, reusable intro."""
from fractions import Fraction
import json
import re
from pathlib import Path
from . import core as c


def ff(args):
    tool = c.binary('ffmpeg')
    c.need(tool, 'FFmpeg missing')
    return c.execute([tool, '-hide_banner', '-y', *args])


def frame_hashes(file):
    result = ff(['-v', 'error', '-i', file, '-map', '0:v:0', '-f', 'framemd5', '-']).stdout
    return [ln.rsplit(',', 1)[-1].strip() for ln in result.splitlines() if ln and not ln.startswith('#')]


def signature(stream):
    return tuple(stream.get(k) for k in ('codec_name', 'profile', 'level', 'width', 'height', 'pix_fmt', 'r_frame_rate', 'time_base'))


def clean_speech(source, output, seconds):
    raw = output.with_name(output.stem + '-raw.wav')
    ff(['-v', 'error', '-i', source, '-vn', '-af', 'aresample=48000,loudnorm=I=-14:TP=-2:LRA=7', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s16le', raw])
    _, _, duration = c.media(raw, 'audio')
    scan = ff(['-i', raw, '-af', 'silencedetect=noise=-45dB:d=0.30', '-f', 'null', '-']).stderr
    starts = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', scan)]
    ends = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', scan)]
    cuts = []
    for start, end in zip(starts, ends):
        if end - start < .30: continue
        if start < .025: cuts.append((0, max(0, end - .08)))
        elif end >= duration - .025: cuts.append((min(duration, start + .14), duration))
        else: cuts.append((start + .10, end - .12))
    kept, cursor = [], 0.0
    for start, end in cuts:
        if start > cursor: kept.append((cursor, start))
        cursor = end
    if cursor < duration: kept.append((cursor, duration))
    speech_seconds = sum(e - s for s, e in kept)
    c.need(kept and speech_seconds > .10, 'Speech file contains no usable speech; inspect the selected voice output')
    c.need(not (len(cuts) == 1 and cuts[0][0] == 0 and cuts[0][1] >= duration - .1), 'Speech file is effectively silent')
    rate = max(1.0, speech_seconds / max(.1, seconds - .12))
    c.need(rate <= 1.2, f'{source.name}: narration requires {rate:.2f}x speed. Re-record shorter/faster or generate a longer take; no video hold was added.')
    graph = [f'[0:a]asplit={len(kept)}' + ''.join(f'[s{i}]' for i in range(len(kept)))]
    for i, (start, end) in enumerate(kept):
        graph.append(f'[s{i}]atrim=start={start}:end={end},asetpts=PTS-STARTPTS,afade=t=in:d=0.002,afade=t=out:st={max(0,end-start-.002)}:d=0.002[p{i}]')
    samples = round(seconds * 48000)
    graph.append(''.join(f'[p{i}]' for i in range(len(kept))) + f'concat=n={len(kept)}:v=0:a=1,atempo={rate:.10f},adelay=50:all=1,apad,atrim=end_sample={samples}[out]')
    ff(['-v', 'error', '-i', raw, '-filter_complex', ';'.join(graph), '-map', '[out]', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s16le', output])
    return {'original_seconds': duration, 'speech_seconds': speech_seconds, 'kept_intervals': kept,
            'tempo_multiplier': rate, 'output_seconds': samples / 48000,
            'review_limit': 'Conservative amplitude-based silence detection is not speech recognition; listen to line boundaries.'}


def concat_file(file, entries):
    # CLI-controlled imported names only. Never interpolate shell commands.
    def quote(path):
        return str(Path(path).resolve()).replace('\\', '/').replace("'", "'\\''")
    file.write_text('ffconcat version 1.0\n' + ''.join(f"file '{quote(p)}'\nduration {d:.12f}\n" for p, d in entries), encoding='utf-8')


def render(path, plan, state):
    c.ready(path, plan, state)
    work = path.parent / 'edit' / c.now().replace(':', '').replace('+', '-')
    work.mkdir(parents=True, exist_ok=False)
    sources = [c.checked_file(path, state['selections'][str(s['scene'])]) for s in plan['scenes']]
    videos = [c.media(f, 'video')[1] for f in sources]
    sig = signature(videos[0])
    c.need(all(signature(v) == sig for v in videos), 'Selected video formats differ. Obtain matching 720p/native-fps takes; source motion will not be silently converted.')
    v = videos[0]
    c.need(v['codec_name'] == 'h264' and v.get('pix_fmt') == 'yuv420p', 'Source-preserving editor currently supports H.264/yuv420p clips')
    fps = Fraction(v['r_frame_rate'])
    c.need(fps > 0 and fps <= 120, 'Invalid source frame rate')
    # A fixed native frame cadence is required for source-copy assembly.
    for stream in videos:
        c.need(stream.get('avg_frame_rate') == stream.get('r_frame_rate'), 'Variable-frame-rate source requires a separately reviewed edit')
    original_hashes = [frame_hashes(f) for f in sources]
    durations = [len(h) / float(fps) for h in original_hashes]
    c.need(all(d > 0 for d in durations), 'A selected source has no decoded frames')
    cfg = c.config(); intro_file = c.LOCAL / cfg['intro']['file']
    intro_video = work / 'intro.mp4'
    _, _, intro_duration = c.media(intro_file, 'video')
    intro_frames = round(intro_duration * float(fps))
    timescale = Fraction(v['time_base']).denominator
    profile = str(v.get('profile', 'High')).lower()
    profile = {'constrained baseline': 'baseline'}.get(profile, profile)
    c.need(profile in ('high', 'main', 'baseline'), 'Unsupported source H.264 profile')
    # Only the intro is normalized to the original scene format. Every story
    # frame is stream-copied and then decoded/hash-compared against its source.
    ff(['-v', 'error', '-i', intro_file, '-map', '0:v:0', '-an', '-vf', f'scale={v["width"]}:{v["height"]}:force_original_aspect_ratio=decrease,pad={v["width"]}:{v["height"]}:(ow-iw)/2:(oh-ih)/2,setsar=1', '-r', str(fps), '-frames:v', str(intro_frames), '-c:v', 'libx264', '-profile:v', profile, '-level:v', str(int(v['level'])/10), '-pix_fmt', 'yuv420p', '-video_track_timescale', str(timescale), '-crf', '18', intro_video])
    _, intro_stream, _ = c.media(intro_video, 'video')
    c.need(signature(intro_stream) == sig, 'Intro encoder cannot match the selected source format')
    intro_length = intro_frames / float(fps)
    intro_wav = work / 'intro.wav'
    ff(['-v', 'error', '-i', intro_file, '-vn', '-af', f'aresample=48000,apad,atrim=end_sample={round(intro_length*48000)}', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s16le', intro_wav])
    audio_files, records = [(intro_wav, intro_length)], []
    for scene, src, duration in zip(plan['scenes'], sources, durations):
        n = scene['scene']; wav = work/f'line-{n:03}.wav'
        if scene['audio_mode'] == 'native':
            # Native character audio and original motion remain on one clock.
            ff(['-v', 'error', '-i', src, '-vn', '-af', f'aresample=48000,apad,atrim=end_sample={round(duration*48000)}', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s16le', wav])
            audit = {'mode': 'native', 'tempo_multiplier': 1, 'timing': 'Original picture/audio clock, reviewed by take reviewer'}
        else:
            speech = c.checked_file(path, state['audio'][str(n)])
            audit = clean_speech(speech, wav, duration)
            audit['mode'] = scene['audio_mode']
        audio_files.append((wav, duration)); records.append({'scene': n, 'source': str(src), 'duration': duration, **audit})
    picture_list, audio_list = work/'picture.ffconcat', work/'speech.ffconcat'
    concat_file(picture_list, [(intro_video, intro_length)] + list(zip(sources, durations)))
    concat_file(audio_list, audio_files)
    temporary = work/'final.mp4'
    ff(['-v', 'error', '-f', 'concat', '-safe', '0', '-i', picture_list, '-f', 'concat', '-safe', '0', '-i', audio_list, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', temporary])
    full_hashes = frame_hashes(temporary)
    expected = [h for scene in original_hashes for h in scene]
    intro_actual = len(frame_hashes(intro_video))
    c.need(full_hashes[intro_actual:] == expected, 'Decoded output story frames differ from originals; render not delivered')
    decoded = ff(['-v', 'error', '-i', temporary, '-f', 'null', '-'])
    c.need(not decoded.stderr.strip(), f'Output decode warnings/errors: {decoded.stderr[-1500:]}')
    final = path.parent / f'final-{c.plan_hash(plan)[:10]}-{work.name}.mp4'
    temporary.replace(final)
    verified_duration = float(c.probe(final)['format']['duration'])
    expected_duration = intro_length + sum(durations)
    c.need(abs(verified_duration - expected_duration) < .12, 'Export duration mismatch')
    report = {'output': str(final), 'plan_sha256': c.plan_hash(plan), 'duration_seconds': verified_duration,
              'intro_seconds': intro_length, 'story_frames': len(expected), 'source_story_frames_identical': True,
              'native_frame_rate': str(fps), 'inserted_story_holds': 0, 'captions': False, 'title': False,
              'added_music': False, 'speech_only': 'Required; native tracks attested by listening reviewer, not machine-isolated', 'scenes': records,
              'limitations': ['Visual and speech reviews are agent/user observations, not a perfection guarantee.', 'Silence detection does not independently verify spoken words or pronunciation.', 'Native character tracks are preserved whole after explicit listening review for unwanted background audio.']}
    c.save(work/'edit-report.json', report)
    delivery = {'video_path': str(final), 'sha256': c.digest(final), 'status': 'awaiting_review', 'duration_seconds': verified_duration,
                'edit_report': str(work/'edit-report.json'), 'chat_markdown': f'![{plan["title"]}]({final.as_posix()})', 'uploaded': False}
    c.save(path.parent/'delivery.json', delivery)
    state['delivery'] = delivery; c.update(path, state)
    return delivery
