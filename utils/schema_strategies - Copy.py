# utils/schema_strategies.py
from __future__ import annotations
import copy, json, os, pathlib
from typing import Any, Mapping, Sequence
import yaml  # type: ignore
from hypothesis_jsonschema import from_schema as hj_from_schema  # type: ignore

_SPEC_CACHE: dict[str, Any] | None = None

def _load_spec() -> Mapping[str, Any]:
    global _SPEC_CACHE
    if _SPEC_CACHE is not None:
        return _SPEC_CACHE
    candidates = []
    if os.getenv("OPENAPI_SPEC_PATH"):
        candidates.append(os.getenv("OPENAPI_SPEC_PATH", ""))
    candidates += [
        "openapi.yaml","openapi.yml","openapi.json",
        os.path.join("inputs","openapi.yaml"),
        os.path.join("inputs","openapi.yml"),
        os.path.join("inputs","openapi.json"),
    ]
    for cand in candidates:
        p = pathlib.Path(cand)
        if p.exists():
            with p.open("r", encoding="utf-8") as f:
                _SPEC_CACHE = yaml.safe_load(f) if p.suffix.lower() in (".yaml",".yml") else json.load(f)
            return _SPEC_CACHE
    raise FileNotFoundError("Set OPENAPI_SPEC_PATH or place openapi.yaml at repo root or inputs/openapi.yaml")

def _resolve_pointer(doc: Any, pointer: str) -> Any:
    cur = doc
    for raw in pointer.split("/"):
        key = raw.replace("~1","/").replace("~0","~")
        if isinstance(cur, Sequence) and not isinstance(cur, (str, bytes, bytearray)):
            cur = cur[int(key)]
        else:
            cur = cur[key]
    return cur

def _deref_local_refs(node: Any, root: Mapping[str, Any]) -> Any:
    if isinstance(node, Mapping):
        if "$ref" in node and isinstance(node["$ref"], str) and node["$ref"].startswith("#/"):
            target = copy.deepcopy(_resolve_pointer(root, node["$ref"][2:]))
            for k, v in node.items():
                if k != "$ref":
                    target[k] = v
            return _deref_local_refs(target, root)
        return {k: _deref_local_refs(v, root) for k, v in node.items()}
    if isinstance(node, list):
        return [_deref_local_refs(v, root) for v in node]
    return node

def strategy_from_schema(schema: Mapping[str, Any]):
    root = _load_spec()
    resolved = _deref_local_refs(copy.deepcopy(schema), root)
    return hj_from_schema(resolved)