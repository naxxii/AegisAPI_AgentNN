
from jinja2 import Template
from pathlib import Path
from typing import List
from .flow_planner import Flow
from .data_synth import synthesize_from_schema

FLOW_TEMPLATE = """
import pytest, httpx, json

BASE_URL = "{{ base_url }}"
TIMEOUT = {{ timeout }}

def test_flow_{{ resource }}():
    stored_id = None
    with httpx.Client(timeout=TIMEOUT) as client:
{% for step in steps %}
        # {{ step.method }} {{ step.path }}
{% if step.method == "POST" %}
        payload = {{ payloads[loop.index0] }}
        r = client.post(BASE_URL + "{{ step.path }}", json=payload)
        assert r.status_code in (200,201)
        try:
            data = r.json()
            stored_id = data.get("id") or data.get("{{ resource[:-1] if resource.endswith('s') else resource }}Id") or stored_id
        except Exception:
            pass
{% elif step.method in ("PUT","PATCH") %}
        assert stored_id is not None, "No ID from create step"
        payload = {{ payloads[loop.index0] }}
        r = client.{{ step.method.lower() }}(BASE_URL + "{{ step.path }}".replace("{id}", str(stored_id)), json=payload)
        assert r.status_code < 500
{% elif step.method == "GET" %}
        # replace any {id} with stored_id when possible
        path = "{{ step.path }}"
        if stored_id is not None:
            path = path.replace("{id}", str(stored_id))
        r = client.get(BASE_URL + path)
        assert r.status_code in (200, 201, 204)
{% elif step.method == "DELETE" %}
        assert stored_id is not None, "No ID from create step"
        r = client.delete(BASE_URL + "{{ step.path }}".replace("{id}", str(stored_id)))
        assert r.status_code in (200, 202, 204)
{% endif %}
{% endfor %}
"""

class FlowGenerator:
    def emit_flows(self, flows: List[Flow], out_dir: str, base_url: str, timeout: int = 20):
        out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
        for flow in flows:
            payloads = []
            for step in flow.steps:
                if step.request_body_schema:
                    payloads.append(synthesize_from_schema(step.request_body_schema))
                else:
                    payloads.append({})
            tmpl = Template(FLOW_TEMPLATE)
            code = tmpl.render(resource=flow.resource, steps=flow.steps, payloads=payloads, base_url=base_url, timeout=timeout)
            Path(out, f"test_flow_{flow.resource}.py").write_text(code, encoding="utf-8")
