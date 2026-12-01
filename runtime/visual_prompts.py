"""Compile locked plan fields into original-style stills and separate motion prompts."""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from studio import core as c


def style_lock():
    source=(ROOT/'prompts/original/style_reference.md').read_text(encoding='utf-8')
    match=re.search(r'`([^`]+)`',source)
    c.need(match,'Original visual style lock is missing')
    return match[1]


def tag(asset):
    return '@'+asset if asset.startswith('CHAR-') else '#BGD-'+asset.removeprefix('BG-')


def compile_plan(project):
    path,plan,state=c.project(project)
    from runtime.run_lifecycle import require_active
    require_active(path)
    c.approved(plan,state)
    lock=style_lock();images={};motions={}
    characters={x['id']:x for x in plan['characters']}
    backgrounds={x['id']:x for x in plan['backgrounds']}
    negative=('One single composition, no panels, split screen, storyboard grid or montage. '
              'No anime/manga character redesign, chibi proportions, 3D or photorealism. '
              'No extra characters, duplicate props, writing or watermark.')
    for asset in plan['characters']:
        kind=asset.get('reference_kind')
        if kind is None:
            part_name=re.search(r'\b(?:hand|arm|foot|leg|eye|head)\b',asset['name'],re.I)
            part_description=re.search(r'\b(?:disembodied|severed|hand-only|body-part)\b',asset['reference_prompt'],re.I)
            kind='body-part' if part_name or part_description else 'human'
        c.need(kind in ('human','creature','body-part','object'),'reference_kind must be human, creature, body-part or object')
        anatomy={
            'human':'Lock natural adult human proportions, exact Indian face, hair, wardrobe and identifying marks. Single full-body neutral three-quarter view, clear face. ',
            'creature':'Preserve only the defined creature/entity anatomy, silhouette, proportions and identifying features. Do not humanize it or add an unplanned face/body. ',
            'body-part':'Show only the defined isolated body part. Preserve its side, skin, visible digit count and attachment boundary; a hand also preserves its cuff/wrist. Do not add a full body or any head, face or limb not explicitly part of this reference. ',
            'object':'Show only the defined object/entity, with its exact shape, materials and markings. Do not add a human body, face or limbs. '
        }[kind]
        images[asset['id']]={'kind':'character','tag':tag(asset['id']),'references':[],
            'prompt':f"{lock}\nCHARACTER REFERENCE: {asset['name']}. {asset['reference_prompt']}\n"
                     +anatomy+'Plain neutral grey studio background. One reference subject only; no scene action. '+negative
                     +'\nREFERENCE STUDIO OVERRIDE: Keep the locked 2D drawing style and character design, but use even studio illumination and a solid neutral grey backdrop for this reference asset. '
                     'No street, room, scenery, rain or story props. Environmental night lighting belongs to the separate background and composed scenes. '
                     'This reference is a single isolated subject, not a story scene.',
            'reference_kind':kind}
    for asset in plan['backgrounds']:
        images[asset['id']]={'kind':'background','tag':tag(asset['id']),'references':[],
            'prompt':f"{lock}\nEMPTY BACKGROUND PLATE: {asset['name']}. {asset['empty_prompt']}\n"
                     'Empty set: no people, ghosts, faces, silhouettes or disembodied hands. '
                     'Preserve the locked room geometry, camera-side orientation, fixed furniture and prop placement. '+negative}
    for scene in plan['scenes']:
        number=scene['scene'];opening=f'opening-{number:03}'
        refs=[scene['background'],*scene['opening_characters']]
        cast='\n'.join(f"{tag(key)} — {characters[key]['name']}: preserve the attached reference's exact identity, anatomy, face/hair when present, wardrobe, colors and identifying marks; use only the scene pose below." for key in scene['opening_characters']) or 'No character is visible in this opening.'
        prompt=(f"{lock}\nONE STILL OPENING FRAME, BEFORE THE ACTION.\n"
                f"BACKGROUND {tag(scene['background'])} — {backgrounds[scene['background']]['name']}: preserve the attached plate's exact room geometry, camera-side orientation, furniture, prop design and lighting; composite only the cast below into that set.\n"
                f"VISIBLE OPENING CAST:\n{cast}\n"
                f"EXACT OPENING POSES, HANDS AND PROP CUSTODY: {scene['opening']}\n"
                f"CAMERA FRAMING AT ITS STARTING POSITION: {scene['camera']}\n"
                'Compose the starting instant only. Use the attached saved reference images/ingredients as identity and room truth. '
                'Do not depict a camera move across multiple views. Do not draw the later motion, final state or the next scene. For a pickup the object remains on its starting surface. '
                +negative)
        images[opening]={'kind':'opening','scene':number,'references':refs,'tags':[tag(key) for key in refs],
                         'prompt':prompt,'excluded_from_still':['action','ending','motion_prompt']}
        audio=('No generated speech or visible talking mouths; exact narration/offscreen recorded speech is added in edit.'
               if scene['audio_mode']!='native' else 'Use an audio-capable model for only the named speaker and exact supplied dialogue, others silent. Verify native sync; do not use a silent model for this mode.')
        motions[str(number)]={'opening_asset':opening,'speaker':plan['script'][number-1]['speaker'],
            'exact_speech':plan['script'][number-1]['text'],
            'prompt':f"{lock}\nAnimate the exact attached complete opening image.\n"
                     f"ACTION AFTER OPENING: {scene['action']}\nCAMERA: {scene['camera']}\nENDING: {scene['ending']}\n"
                     f"CONTINUITY: {scene['continuity_from_previous']}\nSOUND CUES: {json.dumps(scene['sound_cues'],ensure_ascii=False)}\n"
                     f"LOCKED MOTION/AUDIO DIRECTIONS: {scene['motion_prompt']}\n"
                     'Keep the selected character identity, wardrobe, anatomy, room and prop count. One continuous shot; no montage, panels or text. '
                     +audio}
    result={'format':'hermes.original-style-prompts.v1','plan_sha256':c.plan_hash(plan),'style_lock':lock,
            'images':images,'motions':motions,'source_manifest':'prompts/original/SOURCE.json'}
    c.save(path.parent/'visual-prompts.json',result)
    return {'compiled':True,'file':str(path.parent/'visual-prompts.json'),'images':len(images),'scenes':len(motions)}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--project',required=True)
    try:print(json.dumps(compile_plan(parser.parse_args().project),ensure_ascii=False,indent=2))
    except (ValueError,KeyError,OSError) as error:
        print('PROMPTS: '+str(error),file=sys.stderr);sys.exit(1)
