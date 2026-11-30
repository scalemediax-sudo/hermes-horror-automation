"""Narrow callback hook for the pinned Hermes Telegram adapter."""
from pathlib import Path


def apply(source):
    path = Path(source)/'gateway/platforms/telegram.py'
    text = path.read_text(encoding='utf-8')
    marker = '# Horror Studio: owner-bound gallery selections bypass the AI.'
    if marker not in text:
        old = '        # --- Model picker callbacks ---'
        if text.count(old) != 1:
            raise RuntimeError('Pinned Telegram callback handler changed. Refusing an unverified gallery patch.')
        new = '''        # Horror Studio: owner-bound gallery selections bypass the AI.
        if data.startswith("hg:"):
            from runtime.gallery_callbacks import handle
            await handle(self, update)
            return

'''+old
        text=text.replace(old,new,1)
        path.write_text(text,encoding='utf-8')
    return {'telegram_scene_multiselect':True}
