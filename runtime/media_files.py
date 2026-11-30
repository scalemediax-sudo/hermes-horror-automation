"""Reject login/error documents before treating a browser download as an image."""
from pathlib import Path


def validate_image_download(file):
    path=Path(file).expanduser()
    with path.open('rb') as stream:head=stream.read(512)
    stripped=head.lstrip(b'\xef\xbb\xbf \t\r\n').lower()
    if stripped.startswith((b'<!doctype html',b'<html',b'<head',b'<body')):
        raise ValueError('Downloaded file is HTML, not an image. Use Flow Download or Save image as in the selected signed-in browser; do not retry unauthenticated curl or register a screenshot.')
    valid=(head.startswith(b'\x89PNG\r\n\x1a\n') or head.startswith(b'\xff\xd8\xff') or
           (head.startswith(b'RIFF') and head[8:12]==b'WEBP'))
    if not valid:
        raise ValueError('File is not a PNG/JPEG/WebP image download. Save the original through the authenticated browser; renaming HTML or screenshots does not recover the source asset.')
