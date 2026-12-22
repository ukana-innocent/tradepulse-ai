import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"

def test_multi_user_workspace_and_analytics():
    uid = uuid.uuid4().hex[:8]
    u1 = client.post("/api/v1/auth/register", json={"full_name": "Trader One", "email": f"t1_{uid}@example.com", "password": "secret123"})
    assert u1.status_code == 201
    h1 = {"Authorization": f"Bearer {u1.json()['access_token']}"}

    u2 = client.post("/api/v1/auth/register", json={"full_name": "Trader Two", "email": f"t2_{uid}@example.com", "password": "secret123"})
    assert u2.status_code == 201
    h2 = {"Authorization": f"Bearer {u2.json()['access_token']}"}

    acc = client.post("/api/v1/accounts", json={"name": "Prop Challenge", "broker": "FTMO", "initial_balance": 10000.0}, headers=h1)
    assert acc.status_code == 201
    acc_id = acc.json()["id"]

    assert client.get(f"/api/v1/accounts/{acc_id}/analytics", headers=h2).status_code == 404

    client.post("/api/v1/trades", json={"account_id": acc_id, "symbol": "EURUSD", "direction": "BUY", "lot_size": 1.0, "entry_price": 1.08, "exit_price": 1.09, "profit": 1000.0}, headers=h1)
    client.post("/api/v1/trades", json={"account_id": acc_id, "symbol": "GBPUSD", "direction": "SELL", "lot_size": 1.0, "entry_price": 1.27, "exit_price": 1.275, "profit": -500.0}, headers=h1)

    metrics = client.get(f"/api/v1/accounts/{acc_id}/analytics", headers=h1).json()
    assert metrics["total_trades"] == 2
    assert metrics["win_rate"] == 50.0
    assert metrics["net_profit"] == 500.0
