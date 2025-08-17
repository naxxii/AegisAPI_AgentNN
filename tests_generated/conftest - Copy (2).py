# tests_generated/conftest.py
from pathlib import Path
import builtins
import yaml
from hypothesis_jsonschema import from_schema

# Load your OpenAPI file once
SPEC_PATH = Path(__file__).resolve().parents[1] / "inputs" / "openapi.yaml"
with SPEC_PATH.open("r", encoding="utf-8") as f:
    spec = yaml.safe_load(f)

_components = (spec or {}).get("components", {})
_schemas = (_components or {}).get("schemas", {}) or {}

def _resolve_refs(schema):
    """
    Very small, local $ref resolver for '#/components/schemas/Name' refs.
    Expands refs before handing to hypothesis-jsonschema.
    """
    if isinstance(schema, dict):
        if "$ref" in schema:
            ref = schema["$ref"]
            if ref.startswith("#/components/schemas/"):
                name = ref.split("/")[-1]
                target = _schemas.get(name, {})
                return _resolve_refs(target)
        # deep-resolve nested structures
        return {k: _resolve_refs(v) for k, v in schema.items()}
    if isinstance(schema, list):
        return [_resolve_refs(x) for x in schema]
    return schema

def strategy_from_schema(schema):
    resolved = _resolve_refs(schema)
    return from_schema(resolved)

# Make it visible to test modules even in decorators at import time
builtins.strategy_from_schema = strategy_from_schema