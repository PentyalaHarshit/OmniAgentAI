from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_list_items():
    r = client.get("/items")
    assert r.status_code == 200
    assert len(r.json()) >= 1
