
from typing import Any, Dict
from faker import Faker
from hypothesis import strategies as st

fake = Faker()

def synthesize_from_schema(schema: Dict[str, Any]) -> Any:
    t = (schema or {}).get("type")
    if t == "object":
        props = schema.get("properties", {}) or {}
        out = {}
        for k, v in props.items():
            out[k] = synthesize_from_schema(v)
        return out
    if t == "array":
        item_schema = schema.get("items", {}) or {}
        return [synthesize_from_schema(item_schema)]
    if t == "string":
        fmt = schema.get("format")
        if fmt == "email": return fake.email()
        if fmt == "date": return fake.date()
        if fmt == "date-time": return fake.iso8601()
        if "enum" in schema: return schema["enum"][0]
        return fake.sentence(nb_words=3)
    if t == "integer":
        return 1
    if t == "number":
        return 1.0
    if t == "boolean":
        return True
    return "sample"

def strategy_from_schema(schema: Dict[str, Any]):
    t = (schema or {}).get("type")
    if t == "object":
        props = schema.get("properties", {}) or {}
        strat_fields = {k: strategy_from_schema(v) for k, v in props.items()}
        return st.fixed_dictionaries(strat_fields)
    if t == "array":
        item_schema = schema.get("items", {}) or {}
        return st.lists(strategy_from_schema(item_schema), min_size=0, max_size=3)
    if t == "string":
        fmt = schema.get("format")
        if fmt == "email": return st.emails()
        if fmt in ("date","date-time"): return st.text(min_size=1, max_size=24)
        if "enum" in schema: return st.sampled_from(schema["enum"])
        return st.text(min_size=0, max_size=32)
    if t == "integer":
        return st.integers(min_value=0, max_value=1_000_000)
    if t == "number":
        return st.floats(allow_nan=False, allow_infinity=False, width=32)
    if t == "boolean":
        return st.booleans()
    return st.nothing()  # unknown
