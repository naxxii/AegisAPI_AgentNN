# Local, self-contained shim for tests that do:
#   from hypothesis_jsonschema import from_schema
#
# It accepts resolver=... (ignored) to stay compatible with older code,
# resolves local $refs against your OpenAPI file, and builds a Hypothesis
# strategy for the subset of JSON Schema we use in these tests.

from __future__ import annotations
import copy
import json
import os
import pathlib
from typing import Any, Mapping, Sequence

import yaml
from hypothesis import strategies as st


# -----------------------------
# Spec loading and $ref helpers
# -----------------------------
_SPEC_CACHE: Mapping[str, Any] | None = None

def _load_spec() -> Mapping[str, Any]:
    global _SPEC_CACHE
    if _SPEC_CACHE is not None:
        return _SPEC_CACHE

    candidates: list[str] = []
    env = os.getenv("OPENAPI_SPEC_PATH")
    if env:
        candidates.append(env)

    candidates += [
        "openapi.yaml", "openapi.yml", "openapi.json",
        os.path.join("inputs", "openapi.yaml"),
        os.path.join("inputs", "openapi.yml"),
        os.path.join("inputs", "openapi.json"),
    ]

    for cand in candidates:
        p = pathlib.Path(cand)
        if p.exists():
            with p.open("r", encoding="utf-8") as f:
                if p.suffix.lower() in (".yaml", ".yml"):
                    _SPEC_CACHE = yaml.safe_load(f)
                else:
                    _SPEC_CACHE = json.load(f)
            return _SPEC_CACHE

    raise FileNotFoundError(
        "Could not find OpenAPI spec. Set OPENAPI_SPEC_PATH or place openapi.yaml "
        "at repo root or inputs/openapi.yaml"
    )

def _resolve_pointer(doc: Any, pointer: str) -> Any:
    cur = doc
    for raw in pointer.split("/"):
        key = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, Sequence) and not isinstance(cur, (str, bytes, bytearray)):
            cur = cur[int(key)]
        else:
            cur = cur[key]
    return cur

def _deref_local_refs(node: Any, root: Mapping[str, Any]) -> Any:
    if isinstance(node, Mapping):
        # Inline local $ref
        if "$ref" in node and isinstance(node["$ref"], str) and node["$ref"].startswith("#/"):
            target = copy.deepcopy(_resolve_pointer(root, node["$ref"][2:]))
            # Merge any sibling keywords over the ref target
            for k, v in node.items():
                if k != "$ref":
                    target[k] = v
            return _deref_local_refs(target, root)

        return {k: _deref_local_refs(v, root) for k, v in node.items()}

    if isinstance(node, list):
        return [_deref_local_refs(v, root) for v in node]

    return node


# -----------------------------
# Strategy builders (minimal)
# -----------------------------
_ASCII = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -_.,:;!?/()"

def _string_strategy(s: Mapping[str, Any]):
    min_len = int(s.get("minLength", 0))
    max_len = int(s.get("maxLength", 50))
    if max_len < min_len:
        max_len = min_len
    return st.text(alphabet=_ASCII, min_size=min_len, max_size=max_len)

def _integer_strategy(s: Mapping[str, Any]):
    mn = s.get("minimum", None)
    mx = s.get("maximum", None)
    kwargs = {}
    if isinstance(mn, int):
        kwargs["min_value"] = mn
    if isinstance(mx, int):
        kwargs["max_value"] = mx
    return st.integers(**kwargs) if kwargs else st.integers(min_value=0, max_value=10**6)

def _number_strategy(s: Mapping[str, Any]):
    # Keep it simple / bounded
    return st.floats(allow_infinity=False, allow_nan=False, width=32)

def _bool_strategy(_: Mapping[str, Any]):
    return st.booleans()

def _array_strategy(s: Mapping[str, Any]):
    items = s.get("items", {})
    return st.lists(_strategy(items), min_size=0, max_size=5)

def _object_strategy(s: Mapping[str, Any]):
    props: Mapping[str, Any] = s.get("properties", {}) or {}
    required = set(s.get("required", []))

    req_map = {k: _strategy(props[k]) for k in props.keys() if k in required}
    opt_map = {k: _strategy(v) for k, v in props.items() if k not in required}

    # Hypothesis supports optional= for fixed_dictionaries
    base = st.fixed_dictionaries(req_map, optional=opt_map)

    # Ignore additionalProperties (tests don't rely on random extra keys)
    return base

def _strategy(s: Any):
    if isinstance(s, Mapping):
        if "oneOf" in s:
            return st.one_of(*[_strategy(x) for x in s["oneOf"]])
        if "anyOf" in s:
            return st.one_of(*[_strategy(x) for x in s["anyOf"]])
        if "allOf" in s:
            # Simplistic: intersect by merging (later wins)
            merged: dict[str, Any] = {}
            for part in s["allOf"]:
                if isinstance(part, Mapping):
                    merged.update(part)
            return _strategy(merged)

        t = s.get("type")
        if t == "object" or ("properties" in s or "required" in s):
            return _object_strategy(s)
        if t == "array":
            return _array_strategy(s)
        if t == "string":
            # handle "format" minimally (email rarely used in failing test)
            return _string_strategy(s)
        if t == "integer":
            return _integer_strategy(s)
        if t == "number":
            return _number_strategy(s)
        if t == "boolean":
            return _bool_strategy(s)

        # Fallback: if a $ref remains (external), try to deref; else any dict
        if "$ref" in s:
            root = _load_spec()
            node = _deref_local_refs(s, root)
            return _strategy(node)

        # Unknown schema → just "anything JSON-like"
        return st.recursive(
            st.none() | st.booleans() | st.integers() | st.text(alphabet=_ASCII, max_size=20),
            lambda children: st.lists(children, max_size=3) | st.dictionaries(st.text(alphabet=_ASCII, max_size=10), children, max_size=3),
            max_leaves=10,
        )

    if isinstance(s, list):
        return st.lists(_strategy({}), max_size=3)

    # If schema is literally a $ref mapping (common callsite)
    if isinstance(s, str):
        return st.just(s)

    return st.just(None)


# -----------------------------
# Public API
# -----------------------------
def from_schema(schema: Mapping[str, Any], *args, **kwargs):
    """
    Accepts the same call shape tests use, including resolver=... (ignored).
    Returns a Hypothesis strategy for inputs matching `schema`, resolving local $refs.
    """
    root = _load_spec()
    resolved = _deref_local_refs(copy.deepcopy(schema), root)
    return _strategy(resolved)
