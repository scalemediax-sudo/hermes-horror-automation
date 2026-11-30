"""Synthetic plans; never presented as approved or live-generated output."""
from copy import deepcopy


def plan(seconds=30, shots=2, supplied=False):
    rows = [{'scene': n, 'speaker': 'NARRATOR', 'text': f'दरवाज़े पर {n} बार दस्तक हुई।'} for n in range(1, shots+1)]
    return {'format': 'antigravity.horror.v1', 'title': 'सिंथेटिक जाँच',
            'script_source': 'supplied' if supplied else 'scratch', 'target_seconds': None if supplied else seconds,
            'script': rows, 'script_options': [{'title': 'A', 'text': ' '.join(r['text'] for r in rows)}] * (1 if supplied else 2),
            'characters': [{'id': 'CHAR-01-MEERA', 'name': 'Meera', 'reference_prompt': 'Adult Indian woman, gray studio.'}],
            'backgrounds': [{'id': 'BG-01-ROOM', 'name': 'room', 'empty_prompt': 'Empty bedroom, table, key.'}],
            'scenes': [{'scene': n, 'background': 'BG-01-ROOM', 'characters': ['CHAR-01-MEERA'],
                        'opening_characters': ['CHAR-01-MEERA'], 'audio_mode': 'narration',
                        'opening': 'Meera beside closed door, key on table.', 'action': 'Meera turns toward the door.',
                        'camera': 'Locked medium shot.', 'ending': 'Meera facing the closed door.',
                        'continuity_from_previous': 'opening shot' if n == 1 else 'Same room, same key on table.',
                        'image_prompt': 'Meera beside closed door, key on table.',
                        'motion_prompt': 'Meera turns; key stays on table.', 'sound_cues': ['knock']}
                       for n in range(1, shots+1)]}


def review(p):
    from studio.core import plan_hash
    return {'plan_sha256': plan_hash(p), 'scenes': [
        {'scene': s['scene'], **{k: {'pass': True, 'observation': 'Synthetic fixture assessment.'} for k in
            ('line_action', 'pre_action', 'continuity', 'visible_references', 'prop_custody')}} for s in p['scenes']]}
