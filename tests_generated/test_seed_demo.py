import httpx

def test_seed_demo():
    r = httpx.get('https://jsonplaceholder.typicode.com/posts')
    assert r.status_code == 200
