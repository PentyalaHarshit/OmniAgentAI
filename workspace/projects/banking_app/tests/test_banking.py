from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_health():
    assert client.get("/health").json()["status"] == "ok"

def test_login_and_accounts():
    token = client.post("/login", data={"username": "alice", "password": "secret"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    r = client.get("/accounts", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) >= 2
