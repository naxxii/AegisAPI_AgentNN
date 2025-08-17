from __future__ import annotations
import os, sys, pathlib, builtins

ROOT = pathlib.Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# default OPENAPI_SPEC_PATH if not set
if not os.getenv("OPENAPI_SPEC_PATH"):
    for cand in ("openapi.yaml","openapi.yml","inputs/openapi.yaml","inputs/openapi.yml"):
        if (ROOT / cand).exists():
            os.environ["OPENAPI_SPEC_PATH"] = str(ROOT / cand)
            break

# expose robust strategy globally for tests that expect it
from utils.schema_strategies import strategy_from_schema
builtins.strategy_from_schema = strategy_from_schema

# compatibility shim: ignore deprecated resolver= kwarg
try:
    import hypothesis_jsonschema as _hj  # type: ignore
    def _patched_from_schema(schema, *args, **kwargs):
        return strategy_from_schema(schema)
    _hj.from_schema = _patched_from_schema  # type: ignore[attr-defined]
except Exception:
    pass