"""Bind original downloads and explicit visual inspection to exact input hashes."""
import re
from pathlib import Path
from studio import core as c
from runtime.media_files import validate_image_download
from runtime.operation_store import save


def verify_asset(file: Path, expected: dict, observed: dict) -> dict:
    errors=[]; digest=None; dimensions=None
    try:
        validate_image_download(file); digest=c.digest(file)
        streams=[s for s in c.probe(file)['streams'] if s['codec_type']=='video']
        if len(streams)!=1: errors.append('Expected one decoded still image stream.')
        else: dimensions=[streams[0].get('width'),streams[0].get('height')]
    except (OSError,ValueError,KeyError): errors.append('Original image could not be decoded; HTML/login pages are not assets.')
    if dimensions is None or dimensions!=observed.get('dimensions') or not all(type(x) is int and x>0 for x in dimensions):
        errors.append('Decoded dimensions must match the observed original.')
    if observed.get('download')!={'method':'browser-original','confirmed':True}:
        errors.append('A confirmed original browser download is required; screenshots are diagnostics only.')
    for key in ('provider_project_id','provider_media_id'):
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,200}',str(observed.get(key,''))): errors.append('Missing or unsafe provider identity.')
    for key in ('provider_project_id','provider_media_id','submission_receipt'):
        if key in expected and observed.get(key)!=expected[key]:errors.append('Provider project, submission or selected output does not match the bound job.')
    if observed.get('prompt_sha256')!=expected.get('prompt_sha256') or observed.get('dependencies')!=expected.get('dependencies'):
        errors.append('Prompt or reference hashes do not match this asset.')
    inspection=observed.get('inspection') or {}
    if (inspection.get('sha256')!=digest or not digest or inspection.get('asset_id')!=expected.get('asset_id') or
        any(inspection.get(k) is not True for k in ('identity_match','prompt_match','original_not_screenshot')) or
        not isinstance(inspection.get('observation'),str) or not inspection['observation'].strip()):
        errors.append('Missing, failed or stale visual inspection for this exact file and asset.')
    provenance={'status':'verified-original' if not errors else 'unverified','sha256':digest,
                'provider_project_id':observed.get('provider_project_id') if not errors else None,
                'provider_media_id':observed.get('provider_media_id') if not errors else None,
                'submission_receipt':observed.get('submission_receipt') if not errors else None,
                'prompt_sha256':expected.get('prompt_sha256'),'dependencies':expected.get('dependencies'),
                'dimensions':dimensions,'inspection_basis':'explicit agent/user visual attestation; not automatic image recognition'}
    return {'ready':not errors,'errors':errors,'sha256':digest,'provenance':provenance}


def instruction_status(source: Path, installed: Path) -> dict:
    source_hash=c.digest(source) if source.is_file() else None
    installed_hash=c.digest(installed) if installed.is_file() else None
    return {'source_sha256':source_hash,'installed_sha256':installed_hash,
            'status':'missing' if not source_hash or not installed_hash else 'matching' if source_hash==installed_hash else 'drifted'}


def write_instruction_manifest(source: Path, installed: Path, output: Path) -> dict:
    result=instruction_status(source,installed)
    save(output,{'schema':'adaptive.v1',**result})
    return result
