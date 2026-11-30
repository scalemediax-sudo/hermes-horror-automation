"""Deliver browser screenshot pixels to Hermes, without Telegram MEDIA tags."""
import base64
import binascii
import json
from io import BytesIO
import warnings

MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_TOTAL_BYTES = 12 * 1024 * 1024
MAX_PIXELS = 16 * 1024 * 1024


def screenshot_result(result):
    try:
        from PIL import Image
    except ImportError:
        return json.dumps({'error': 'Screenshot decoding support is missing. Repair the runtime Pillow dependency before visual recovery.',
                           'code': 'screenshot_unavailable', 'input_not_attempted': True})
    parts = []
    texts = []
    images = []
    total = 0
    invalid = False
    for block in result.content or []:
        text = getattr(block, 'text', None)
        if text:
            texts.append(text)
            continue
        if getattr(block, 'type', None) != 'image':
            continue
        data = getattr(block, 'data', '')
        mime = getattr(block, 'mimeType', '')
        if mime not in ('image/png', 'image/jpeg', 'image/webp') or not isinstance(data, str) or len(data) > (MAX_IMAGE_BYTES + 2) // 3 * 4:
            invalid = True
            continue
        try:
            raw = base64.b64decode(data, validate=True)
        except (ValueError, binascii.Error):
            invalid = True
            continue
        signature = ((mime == 'image/png' and raw.startswith(b'\x89PNG\r\n\x1a\n')) or
                     (mime == 'image/jpeg' and raw.startswith(b'\xff\xd8\xff')) or
                     (mime == 'image/webp' and raw.startswith(b'RIFF') and raw[8:12] == b'WEBP'))
        if not signature or not raw or len(raw) > MAX_IMAGE_BYTES or total + len(raw) > MAX_TOTAL_BYTES or len(images) >= 4:
            invalid = True
            continue
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('error', Image.DecompressionBombWarning)
                with Image.open(BytesIO(raw)) as image:
                    if image.format != {'image/png': 'PNG', 'image/jpeg': 'JPEG', 'image/webp': 'WEBP'}[mime] or image.width * image.height > MAX_PIXELS:
                        raise ValueError('Screenshot dimensions/format are unsupported.')
                    image.verify()
                with Image.open(BytesIO(raw)) as image:
                    image.load()
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombWarning, Image.DecompressionBombError):
            invalid = True
            continue
        total += len(raw)
        images.append({'type': 'image_url', 'image_url': {'url': f'data:{mime};base64,{data}'}})
    if not images or invalid:
        return json.dumps({'error': 'Browser screenshot pixels were missing, invalid or exceeded the image limit. Do not infer screen contents or choose mouse coordinates from this result.',
                           'code': 'screenshot_unavailable', 'input_not_attempted': True})
    summary = '\n'.join(texts) or 'Current browser screenshot. Inspect these pixels before choosing a visual action.'
    structured = getattr(result, 'structuredContent', None)
    if structured is not None:
        summary += '\nBrowser structured evidence: ' + json.dumps(structured, ensure_ascii=False)
    fallback = ('Screenshot pixels are available only in this tool result\'s image parts. '
                'If you received text alone, visual input was not delivered: do not infer image contents or mouse coordinates. '
                'Check model/provider image support before visual recovery.\n' + summary)
    parts.append({'type': 'text', 'text': fallback})
    parts.extend(images)
    return {'_multimodal': True, 'content': parts, 'text_summary': fallback,
            'meta': {'source': 'browser_screenshot', 'structuredContent': structured}}
