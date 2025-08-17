import pytest
import requests
import yaml
from jsonschema import RefResolver
from hypothesis import given, settings
from hypothesis_jsonschema import from_schema

# Load the OpenAPI spec to resolve refs
with open("inputs/openapi.yaml", "r", encoding="utf-8") as f:
    OPENAPI_SPEC = yaml.safe_load(f)

RESOLVER = RefResolver("", OPENAPI_SPEC)

BASE_URL = "https://jsonplaceholder.typicode.com"


@pytest.mark.parametrize("payload", [
    {"title": "hello", "body": "world", "userId": 1},
    {"title": "a", "body": "bbbbbbbbbbbbbbbbbbbbbbbbbbbb", "userId": 1}
])
def test_post_posts_examples(payload):
    """Schema contract test using example payloads from spec."""
    r = requests.post(f"{BASE_URL}/posts", json=payload)
    assert r.status_code in (200, 201)
    data = r.json()
    assert isinstance(data, dict)
    assert "id" in data


@given(payload=from_schema({"$ref": "#/components/schemas/NewPost"}, resolver=RESOLVER))
@settings(max_examples=10)
def test_post_posts_fuzz(payload):
    """Fuzz test POST /posts with generated payloads from schema."""
    r = requests.post(f"{BASE_URL}/posts", json=payload)
    assert r.status_code in (200, 201, 400)


def test_post_posts_minimal():
    """Minimal payload test."""
    payload = {"title": "hi", "body": "there", "userId": 1}
    r = requests.post(f"{BASE_URL}/posts", json=payload)
    assert r.status_code in (200, 201)