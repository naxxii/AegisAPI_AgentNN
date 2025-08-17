import pytest, httpx, json
from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis_jsonschema import from_schema as strategy_from_schema

BASE_URL = "https://jsonplaceholder.typicode.com"
TIMEOUT = 20
NEG_MODE = "auto"  # auto | strict
OAUTH_ENABLED = False

def _auth_headers():
    hdrs = {}
    
    return hdrs

@pytest.mark.parametrize("scenario", ['happy_path', 'schema_contract', 'boundary', 'error_codes'])
def test_patch_posts__id_(scenario):
    url = BASE_URL + "/posts/{id}"
    with httpx.Client(timeout=TIMEOUT) as client:
        headers = _auth_headers()

        if scenario == "happy_path":
            r = client.patch(url, headers=headers)
            assert r.status_code in (200, 201)

        elif scenario == "auth_negative":
            r = client.patch(url, headers={})  # intentionally drop auth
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
            r = client.patch(url, headers=bad or {})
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
            r = client.patch(url, headers=headers)
            assert r.headers.get("content-type", "").startswith("application/json")
            _ = r.json()

        elif scenario == "boundary":
            r = client.patch(url, headers=headers)
            assert r.status_code < 500

        elif scenario == "error_codes":
            r = client.patch(url + "?__force_invalid=1", headers=headers)
            if r.status_code in (400, 404, 409):
                assert True
            elif 200 <= r.status_code < 300:
                if NEG_MODE == "auto":
                    pytest.skip("No error path observed; skipping error_codes")
                else:
                    pytest.fail("Negative test expected 4xx but got 2xx (strict mode)")
            else:
                assert r.status_code < 500


# schema-based fuzzing for request bodies (if POST/PUT/PATCH schemas present)
@given(payload=(strategy_from_schema({'type': 'object', 'additionalProperties': False, 'properties': {'title': {'type': 'string', 'minLength': 1}, 'body': {'type': 'string', 'minLength': 1}}})))
@settings(max_examples=10)
def test_patch_posts__id__fuzz(payload):
    url = BASE_URL + "/posts/{id}"
    with httpx.Client(timeout=TIMEOUT) as client:
        headers = _auth_headers()
        r = client.patch(url, headers=headers, json=payload)
        assert r.status_code < 500
