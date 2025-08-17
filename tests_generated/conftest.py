from __future__ import annotations
import os
from hypothesis import settings, HealthCheck, Verbosity

try:
    from utils.schema_strategies import strategy_from_schema  # noqa: F401
except Exception:
    pass

settings.register_profile(
    "default",
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow],
    max_examples=10,
    verbosity=Verbosity.normal,
)
settings.load_profile("default")

BASE_URL = os.getenv("BASE_URL", "https://jsonplaceholder.typicode.com")
TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "10"))

def _auth_headers() -> dict[str, str]:
    return {}

__all__ = ["BASE_URL", "TIMEOUT", "_auth_headers"]