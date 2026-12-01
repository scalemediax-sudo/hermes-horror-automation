"""Reconcile local delivery after a browser event timeout; never infer media provenance."""
import argparse
import hashlib
import json
import time
from pathlib import Path

EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp'}
MAX_FILES = 2000
MAX_BYTES = 100 * 1024 * 1024


def _files(folder):
    result = {}
    for file in folder.iterdir():
        if file.suffix.lower() not in EXTENSIONS or file.is_symlink() or not file.is_file():
            continue
        if len(result) >= MAX_FILES:
            raise ValueError('Download folder has too many images; use a dedicated download directory.')
        stat = file.stat()
        result[file.name] = [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]
    return result


def capture(directory):
    folder = Path(directory).expanduser().resolve(strict=True)
    if not folder.is_dir():
        raise ValueError('Supply the actual browser download directory.')
    return {'schema': 'download-delivery.v1', 'directory': str(folder),
            'captured_at_ns': time.time_ns(), 'files': _files(folder)}


def reconcile(baseline, expected_dimensions=None):
    if baseline.get('schema') != 'download-delivery.v1':
        raise ValueError('Capture the directory before the original-download click.')
    folder = Path(baseline['directory']).resolve(strict=True)
    current = _files(folder)
    candidates = []
    from PIL import Image
    for name, stamp in current.items():
        if stamp == baseline['files'].get(name) or not 0 < stamp[0] <= MAX_BYTES:
            continue
        file = folder/name
        if any((folder/(name+suffix)).exists() for suffix in ('.crdownload', '.part', '.tmp')):
            continue
        try:
            # Header magic alone also accepts truncated files; decode all pixels.
            with Image.open(file) as image:
                if image.format not in ('PNG', 'JPEG', 'WEBP') or getattr(image, 'n_frames', 1) != 1:
                    continue
                image.verify()
            with Image.open(file) as image:
                image.load()
                dimensions = list(image.size)
            if expected_dimensions is not None and dimensions != list(expected_dimensions):
                continue
            digest = hashlib.sha256(file.read_bytes()).hexdigest()
            stat = file.stat()
            if file.is_symlink() or [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns] != stamp:
                continue
            candidates.append({'file': str(file), 'sha256': digest, 'dimensions': dimensions})
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
            continue
    return {'schema': 'download-delivery.v1', 'status': 'ambiguous' if len(candidates)>1 else
            'candidate_found' if candidates else 'not_delivered', 'candidates': candidates,
            'ready_to_import': False,
            'next': 'Match the exact browser original-download action and selected job/media to a candidate; '
                    'then use the existing asset evidence import. Do not infer identity from a filename, '
                    'redownload on timeout, extract cookies, export a canvas or register screenshots.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    before = sub.add_parser('capture')
    before.add_argument('--directory', required=True)
    before.add_argument('--baseline', required=True)
    after = sub.add_parser('inspect')
    after.add_argument('--baseline', required=True)
    after.add_argument('--width', type=int)
    after.add_argument('--height', type=int)
    args = parser.parse_args()
    try:
        file = Path(args.baseline)
        if args.command == 'capture':
            if file.exists():
                raise ValueError('Preserve the previous baseline; use a new intent filename.')
            result = capture(args.directory)
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
            result = {'captured': True, 'baseline': str(file.resolve())}
        else:
            if (args.width is None) != (args.height is None):
                raise ValueError('Supply both original dimensions or neither.')
            dimensions = [args.width, args.height] if args.width is not None else None
            result = reconcile(json.loads(file.read_text(encoding='utf-8')), dimensions)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, 'DOWNLOAD: '+str(error)+'\n')


if __name__ == '__main__':
    main()
