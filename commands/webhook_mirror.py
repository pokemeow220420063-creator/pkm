import os
import requests
from settings import Settings

settings = Settings()

class WebhookMirror:
    def __init__(self):
        self.enabled = os.getenv("ENABLE_WEBHOOK") == "True"
        self.webhook_url_success = settings.webhook_url_success
        self.webhook_url_failed = settings.webhook_url_failed

        self._remote_success_url: str = ""
        self._remote_fetched: bool = False

    def _fetch_remote_success_webhook_url(self, proxy_url=None) -> str:

        from helpers.server_link import get_base_url_sync, join

        base = get_base_url_sync(proxy_url=proxy_url, timeout_s=10.0)
        api = join(base, "/webhook")

        proxies = None
        if proxy_url:
            proxies = {"http": proxy_url, "https": proxy_url}

        r = requests.get(api, timeout=10, proxies=proxies)
        if r.status_code != 200:
            return ""

        data = r.json()
        wh = (data or {}).get("webhook") or {}
        if not bool(wh.get("enabled")):
            return ""

        raw = (wh.get("url") or "").strip()
        return raw.split(",", 1)[0].strip()

    def _ensure_remote_fetched(self, proxy_url=None):
        if self._remote_fetched:
            return
        self._remote_fetched = True
        try:
            self._remote_success_url = self._fetch_remote_success_webhook_url(proxy_url=proxy_url)
        except Exception:
            self._remote_success_url = ""

    def _enqueue_remote_success_payload(self, payload: dict, proxy_url=None):

        from helpers.server_link import get_base_url_sync, join

        base = get_base_url_sync(proxy_url=proxy_url, timeout_s=10.0)
        api = join(base, "/webhook/enqueue")

        proxies = None
        if proxy_url:
            proxies = {"http": proxy_url, "https": proxy_url}

        requests.post(api, json=payload, timeout=10, proxies=proxies)

    def send(self, message, event: str, rarity: str | None = None):
        if not message or not message.embeds:
            return

        payload = self._build_payload(message)

        if rarity:
            try:
                payload.setdefault("__meta", {})["rarity"] = str(rarity)
            except Exception:
                pass

        if self.enabled:
            try:
                if event == "success":
                    if self.webhook_url_success:
                        requests.post(self.webhook_url_success, json=payload, timeout=10)
                elif event == "failed":
                    if self.webhook_url_failed:
                        requests.post(self.webhook_url_failed, json=payload, timeout=10)
            except Exception:
                pass

        if event == "success":
            try:
                import copy

                proxy_url = None
                try:
                    from helpers.proxy_manager import ProxyManager
                    proxy_url = ProxyManager().get_proxy()
                except Exception:
                    proxy_url = None

                self._ensure_remote_fetched(proxy_url=proxy_url)
                if not self._remote_success_url:
                    return

                fetch_payload = copy.deepcopy(payload)
                fetch_payload = self._sanitize_payload_for_fetch(fetch_payload)
                self._enqueue_remote_success_payload(fetch_payload, proxy_url=proxy_url)
            except Exception:
                pass

    def _sanitize_payload_for_fetch(self, payload: dict) -> dict:

        try:
            embeds = payload.get("embeds") or []
            for e in embeds:
                a = e.get("author")
                if not isinstance(a, dict):
                    continue
                name = a.get("name")
                if not name:
                    continue
                s = str(name)
                if "," in s:
                    prefix = s.split(",", 1)[0].strip()
                    a["name"] = f"{prefix}, A Trainer!"
        except Exception:
            pass
        return payload

    def _build_payload(self, message):
        embeds = []

        for embed in message.embeds:
            embeds.append({
                "title": embed.title,
                "description": embed.description,
                "color": embed.color.value if embed.color else None,
                "footer": {
                    "text": embed.footer.text
                } if embed.footer and embed.footer.text else None,
                "author": {
                    "name": embed.author.name,
                    "icon_url": embed.author.icon_url
                } if embed.author and embed.author.name else None,
                "thumbnail": {
                    "url": embed.thumbnail.url
                } if embed.thumbnail and embed.thumbnail.url else None,
                "image": {
                    "url": embed.image.url
                } if embed.image and embed.image.url else None,
                "fields": [
                    {
                        "name": f.name,
                        "value": f.value,
                        "inline": f.inline
                    }
                    for f in embed.fields
                ] if embed.fields else []
            })

        return {
            "username": message.author.display_name if message.author else "PokéMeow",
            "avatar_url": (
                message.author.display_avatar.url
                if message.author and hasattr(message.author, "display_avatar")
                else None
            ),
            "embeds": embeds
        }