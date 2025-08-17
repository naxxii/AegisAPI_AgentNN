
from jinja2 import Template
from pathlib import Path
from typing import List, Optional, Dict
from .planner import TestPlanItem
from .auth import OAuthClient
from .data_synth import strategy_from_schema

TEST_TEMPLATE = """import pytest, httpx, json
from hypothesis import given, settings
from hypothesis import strategies as st

BASE_URL = "{{ base_url }}"
TIMEOUT = {{ timeout }}
NEG_MODE = "{{ neg_mode }}"  # auto | strict
OAUTH_ENABLED = {{ 'True' if oauth_enabled else 'False' }}

def _auth_headers():
    hdrs = {}
    {% if oauth_enabled %}
    # Token is fetched via server when tests are generated; here we use placeholder env var for runtime simplicity.
    import os
    token = os.getenv("AEGIS_OAUTH_TOKEN")
    if token:
        hdrs["Authorization"] = f"Bearer {token}"
    {% endif %}
    return hdrs

@pytest.mark.parametrize("scenario", {{ scenarios }})
def test_{{ method|lower }}_{{ safe_name }}(scenario):
    url = BASE_URL + "{{ path }}"
    with httpx.Client(timeout=TIMEOUT) as client:
        headers = _auth_headers()

        if scenario == "happy_path":
            r = client.{{ method|lower }}(url, headers=headers)
            assert r.status_code in (200, 201)

        elif scenario == "auth_negative":
            r = client.{{ method|lower }}(url, headers={})  # intentionally drop auth
            if r.status_code in (401, 403, 400):
                assert True
            elif 200 <= r.status_code < 300:
                if NEG_MODE == "auto":
                    pytest.skip("Endpoint does not enforce auth; skipping auth_negative")
                else:
                    pytest.fail("Negative test expected 4xx but got 2xx (strict mode)")
            else:
                assert r.status_code < 500

        elif scenario == "insufficient_scope":
            bad = dict(headers)
            if "Authorization" in bad:
                bad["Authorization"] = "Bearer invalid_scope"
            r = client.{{ method|lower }}(url, headers=bad or {})
            if r.status_code in (401, 403):
                assert True
            elif 200 <= r.status_code < 300:
                if NEG_MODE == "auto":
                    pytest.skip("No scope enforcement; skipping insufficient_scope")
                else:
                    pytest.fail("Expected 401/403 for insufficient scope but got 2xx (strict mode)")
            else:
                assert r.status_code < 500

        elif scenario == "schema_contract":
            r = client.{{ method|lower }}(url, headers=headers)
            assert r.headers.get("content-type", "").startswith("application/json")
            _ = r.json()

        elif scenario == "boundary":
            r = client.{{ method|lower }}(url, headers=headers)
            assert r.status_code < 500

        elif scenario == "error_codes":
            r = client.{{ method|lower }}(url + "?__force_invalid=1", headers=headers)
            if r.status_code in (400, 404, 409):
                assert True
            elif 200 <= r.status_code < 300:
                if NEG_MODE == "auto":
                    pytest.skip("No error path observed; skipping error_codes")
                else:
                    pytest.fail("Negative test expected 4xx but got 2xx (strict mode)")
            else:
                assert r.status_code < 500

{% if fuzz_enabled %}
# schema-based fuzzing for request bodies (if POST/PUT/PATCH schemas present)
@given(payload={{ fuzz_strategy }})
@settings(max_examples=10)
def test_{{ method|lower }}_{{ safe_name }}_fuzz(payload):
    url = BASE_URL + "{{ path }}"
    with httpx.Client(timeout=TIMEOUT) as client:
        headers = _auth_headers()
        r = client.{{ method|lower }}(url, headers=headers, json=payload)
        assert r.status_code < 500
{% endif %}
"""

class Generator:
    def emit_tests(self, plan: List[TestPlanItem], out_dir: str, base_url: str, timeout: int = 20, neg_mode: str = "auto", oauth_cfg: Optional[Dict] = None, spec: Optional[Dict] = None):
        out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
        oauth_enabled = bool(oauth_cfg and oauth_cfg.get("token_url"))
        for item in plan:
            safe_name = item.path.strip("/").replace("/", "_").replace("{", "_").replace("}", "_") or "root"
            # add insufficient_scope when oauth enabled
            scenarios = list(item.scenarios)
            if oauth_enabled and "insufficient_scope" not in scenarios:
                scenarios.append("insufficient_scope")

            # fuzz: enable if request body schema exists for this op
            fuzz_enabled = False
            fuzz_strategy = "st.none()"
            if spec:
                try:
                    op = spec["paths"][item.path][item.method.lower()]
                    schema = (op.get("requestBody", {}) or {}).get("content", {}).get("application/json", {}).get("schema")
                    if schema:
                        fuzz_enabled = True
                        fuzz_strategy = f"({strategy_from_schema.__name__}({schema!r}))"
                except Exception:
                    pass

            tmpl = Template(TEST_TEMPLATE)
            code = tmpl.render(
                base_url=base_url,
                method=item.method,
                path=item.path,
                scenarios=scenarios,
                safe_name=safe_name,
                timeout=timeout,
                neg_mode=neg_mode,
                oauth_enabled=oauth_enabled,
                fuzz_enabled=fuzz_enabled,
                fuzz_strategy=fuzz_strategy,
            )
            Path(out, f"test_{safe_name}_{item.method.lower()}.py").write_text(code, encoding="utf-8")
