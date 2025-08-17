import json
from pathlib import Path
import pytest
from hypothesis_jsonschema import from_schema as _from_schema
from hypothesis_jsonschema._resolve import LocalResolver
import yaml

# Load full OpenAPI spec
OPENAPI_FILE = Path(__file__).parent.parent / "inputs" / "openapi.yaml"
with OPENAPI_FILE.open("r", encoding="utf-8") as f:
    if OPENAPI_FILE.suffix.lower() in (".yaml", ".yml"):
        FULL_SPEC = yaml.safe_load(f)
    else:
        FULL_SPEC = json.load(f)

# Prepare a resolver based on the *full* spec
RESOLVER = LocalResolver("", FULL_SPEC)

def strategy_from_schema(schema):
    """
    Generate Hypothesis strategies, resolving $refs using FULL_SPEC.
    """
    if isinstance(schema, dict) and "$ref" in schema:
        ref = schema["$ref"]
        if ref.startswith("#/"):  # local reference
            resolved = RESOLVER.resolve_fragment(FULL_SPEC, ref.lstrip("#/"))
            return _from_schema(resolved, resolver=RESOLVER)
    # fallback for non-$ref schemas
    return _from_schema(schema, resolver=RESOLVER)

@pytest.fixture(autouse=True)
def _inject_strategy(monkeypatch):
    """
    Ensure generated tests see our patched strategy_from_schema.
    """
    import builtins
    builtins.strategy_from_schema = strategy_from_schema