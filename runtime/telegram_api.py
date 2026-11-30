"""Small Bot API adapter for owner binding and scene galleries."""
import json
import time


class Telegram:
    def __init__(self, token):
        if not token or ':' not in token:
            raise ValueError('Set TELEGRAM_BOT_TOKEN in the local .env')
        self._base = 'https://api.telegram.org/bot'+token+'/'

    def call(self, method, data=None, files=None):
        import requests
        positions = [(value[1], value[1].tell()) for value in (files or {}).values()]
        for attempt in range(3):
            for stream, position in positions:
                stream.seek(position)
            try:
                response = requests.post(self._base+method, data=data or {}, files=files,
                                         timeout=(10, 90))
                payload = response.json()
            except Exception:
                raise RuntimeError('Telegram '+method+' connection failed. Check network/TLS and retry this stage; credentials withheld.') from None
            if response.status_code == 429 and attempt < 2:
                delay = min(30, max(1, int(payload.get('parameters', {}).get('retry_after', 2))))
                time.sleep(delay)
                continue
            if not response.ok or not payload.get('ok'):
                raise RuntimeError('Telegram '+method+' failed (HTTP '+str(response.status_code)+'). Credentials withheld.')
            return payload['result']
        raise RuntimeError('Telegram rate limit persists; resume later.')
