from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.core.database import Base, get_db

# Use an isolated in-memory SQLite database so tests never touch production data
SQLALCHEMY_TEST_URL = "sqlite:///./test_tradepulse.db"
engine = create_engine(SQLALCHEMY_TEST_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def setup_module(module):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def teardown_module(module):
    Base.metadata.drop_all(bind=engine)


def test_health_and_root():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"


def test_full_trade_lifecycle_and_ai_audit():
    # 1. Create a trading account
    acc_res = client.post("/api/v1/accounts", json={
        "name": "Velvet Scalper Live",
        "broker": "IC Markets",
        "initial_balance": 10000.0
    })
    assert acc_res.status_code == 201
    account_id = acc_res.json()["id"]

    # 2. Ingest winning and losing trades
    sample_trades = [
        {"account_id": account_id, "symbol": "EURUSD", "direction": "BUY", "lot_size": 1.0, "entry_price": 1.0850, "exit_price": 1.0900, "profit": 500.0},
        {"account_id": account_id, "symbol": "XAUUSD", "direction": "SELL", "lot_size": 0.5, "entry_price": 2350.0, "exit_price": 2360.0, "profit": -500.0},
        {"account_id": account_id, "symbol": "EURUSD", "direction": "BUY", "lot_size": 1.0, "entry_price": 1.0900, "exit_price": 1.0980, "profit": 800.0},
    ]
    for trade in sample_trades:
        t_res = client.post("/api/v1/trades", json=trade)
        assert t_res.status_code == 201

    # 3. Verify analytics math (Win rate = 66.67%, Net Profit = 800.0, Max DD = 4.76%)
    analytics_res = client.get(f"/api/v1/accounts/{account_id}/analytics")
    assert analytics_res.status_code == 200
    data = analytics_res.json()
    assert data["total_trades"] == 3
    assert data["win_rate"] == 66.67
    assert data["net_profit"] == 800.0
    assert data["current_balance"] == 10800.0
    assert data["max_drawdown_pct"] == 4.76

    # 4. Verify AI Trade Audit endpoint
    audit_res = client.post(f"/api/v1/accounts/{account_id}/ai-audit")
    assert audit_res.status_code == 200
    audit_data = audit_res.json()
    assert audit_data["risk_rating"] == "Low"
    assert len(audit_data["recommendations"]) == 3