from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.core.database import Base, engine, get_db
from app.models.trade import TradingAccount, Trade
from app.services.analytics import calculate_account_metrics
from app.services.ai_coach import generate_ai_trade_audit
from app.services.importer import parse_broker_report

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="TradePulse AI API",
    description="Algorithmic Trading Journal, Risk Analytics & AI Strategy Audit REST API",
    version="1.2.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AccountCreate(BaseModel):
    name: str
    broker: str
    initial_balance: float = 10000.0

class TradeCreate(BaseModel):
    account_id: int
    symbol: str
    direction: str
    lot_size: float
    entry_price: float
    exit_price: float
    profit: float

@app.get("/")
def root():
    return {
        "message": "Welcome to TradePulse AI API",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "TradePulse AI API"}

@app.post("/api/v1/accounts", status_code=201)
def create_account(payload: AccountCreate, db: Session = Depends(get_db)):
    account = TradingAccount(**payload.model_dump())
    db.add(account)
    db.commit()
    db.refresh(account)
    return account

@app.get("/api/v1/accounts")
def list_accounts(db: Session = Depends(get_db)):
    return db.query(TradingAccount).all()

@app.post("/api/v1/trades", status_code=201)
def ingest_trade(payload: TradeCreate, db: Session = Depends(get_db)):
    account = db.query(TradingAccount).filter(TradingAccount.id == payload.account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Trading account not found")
    trade = Trade(**payload.model_dump())
    db.add(trade)
    db.commit()
    db.refresh(trade)
    return trade

@app.post("/api/v1/accounts/{account_id}/upload-report", status_code=201)
async def upload_broker_report(
    account_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    account = db.query(TradingAccount).filter(TradingAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Trading account not found")

    raw_bytes = await file.read()
    trades_data = parse_broker_report(file.filename or "report.csv", raw_bytes)
    if not trades_data:
        raise HTTPException(
            status_code=400,
            detail="No valid closed BUY/SELL trades detected. Export an MT4/MT5 HTML Statement or CSV trade history."
        )

    created_trades = [Trade(account_id=account_id, **item) for item in trades_data]
    db.add_all(created_trades)
    db.commit()
    return {"imported_count": len(created_trades), "filename": file.filename}

@app.get("/api/v1/accounts/{account_id}/trades")
def list_account_trades(account_id: int, db: Session = Depends(get_db)):
    account = db.query(TradingAccount).filter(TradingAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Trading account not found")
    return db.query(Trade).filter(Trade.account_id == account_id).all()

@app.delete("/api/v1/trades/{trade_id}")
def delete_trade(trade_id: int, db: Session = Depends(get_db)):
    trade = db.query(Trade).filter(Trade.id == trade_id).first()
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    db.delete(trade)
    db.commit()
    return {"deleted": True, "id": trade_id}

@app.get("/api/v1/accounts/{account_id}/analytics")
def get_analytics(account_id: int, db: Session = Depends(get_db)):
    account = db.query(TradingAccount).filter(TradingAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Trading account not found")
    metrics = calculate_account_metrics(account.trades, account.initial_balance)
    return {"account": account.name, "broker": account.broker, **metrics}

@app.post("/api/v1/accounts/{account_id}/ai-audit")
def run_ai_audit(account_id: int, db: Session = Depends(get_db)):
    account = db.query(TradingAccount).filter(TradingAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Trading account not found")
    metrics = calculate_account_metrics(account.trades, account.initial_balance)
    return generate_ai_trade_audit(account.name, metrics, account.trades)