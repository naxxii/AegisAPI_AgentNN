
from typing import Optional, Dict
import time, requests

class OAuthClient:
    def __init__(self, cfg: Dict):
        self.cfg = cfg or {}
        self._token = None
        self._exp = 0.0

    def enabled(self) -> bool:
        return bool(self.cfg.get("token_url"))

    def token(self) -> Optional[str]:
        if not self.enabled():
            return None
        now = time.time()
        if self._token and now < self._exp - 30:
            return self._token
        data = {
            "grant_type": "client_credentials",
            "client_id": self.cfg.get("client_id"),
            "client_secret": self.cfg.get("client_secret"),
            "scope": self.cfg.get("scope", ""),
        }
        r = requests.post(self.cfg["token_url"], data=data, timeout=15)
        r.raise_for_status()
        js = r.json()
        self._token = js.get("access_token")
        ttl = js.get("expires_in", 3600)
        self._exp = now + float(ttl)
        return self._token
