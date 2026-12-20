from datetime import datetime, timezone
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.core.database import Base, engine, get_db
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token
from app.models.trade import User, TradingAccount, Trade
from app.services.analytics import calculate_account_metrics
from app.services.ai_coach import generate_ai_trade_audit
from app.services.importer import parse_broker_report
from app.services.nl_analytics import answer_custom_analytics_query

Base.metadata.create_all(bind=engine)
with engine.begin() as conn:
    for stmt in [
        "ALTER TABLE trading_accounts ADD COLUMN IF NOT EXISTS user_id INTEGER",
        "ALTER TABLE trades ADD COLUMN IF NOT EXISTS closed_at VARCHAR",
        "ALTER TABLE trades ADD COLUMN IF NOT EXISTS session VARCHAR",
        "ALTER TABLE trades ADD COLUMN IF NOT EXISTS day_of_week VARCHAR",
    ]:
        try:
            conn.execute(text(stmt))
        except Exception:
            pass

app = FastAPI(title="TradePulse AI API", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class RegisterRequest(BaseModel):
    full_name: str
    email: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str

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
    closed_at: Optional[str] = None

class AskQuery(BaseModel):
    question: str

def get_current_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_access_token(authorization.split(" ", 1)[1].strip())
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.query(User).filter(User.id == int(payload["sub"])).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def _get_owned_account(account_id: int, user: User, db: Session) -> TradingAccount:
    acc = db.query(TradingAccount).filter(TradingAccount.id == account_id, TradingAccount.user_id == user.id).first()
    if not acc:
        raise HTTPException(status_code=404, detail="Trading account not found")
    return acc

def _filter_trades(trades, start_date: Optional[str], end_date: Optional[str]):
    res = trades
    if start_date:
        res = [t for t in res if (t.closed_at or "9999-12-31") >= start_date]
    if end_date:
        res = [t for t in res if (t.closed_at or "0000-01-01") <= end_date]
    return res

@app.get("/")
def root():
    return {"message": "Welcome to TradePulse AI API", "docs": "/docs", "health": "/health"}

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "TradePulse AI API"}

@app.post("/api/v1/auth/register", status_code=201)
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    is_first = db.query(User).count() == 0
    user = User(full_name=payload.full_name.strip(), email=email, hashed_password=hash_password(payload.password))
    db.add(user); db.commit(); db.refresh(user)
    if is_first:
        db.query(TradingAccount).filter(TradingAccount.user_id.is_(None)).update({"user_id": user.id})
        db.commit()
    token = create_access_token(user.id, user.email)
    return {"access_token": token, "token_type": "bearer", "user": {"id": user.id, "full_name": user.full_name, "email": user.email}}

@app.post("/api/v1/auth/login")
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_access_token(user.id, user.email)
    return {"access_token": token, "token_type": "bearer", "user": {"id": user.id, "full_name": user.full_name, "email": user.email}}

@app.get("/api/v1/auth/me")
def get_me(user: User = Depends(get_current_user)):
    return {"id": user.id, "full_name": user.full_name, "email": user.email}

@app.post("/api/v1/accounts", status_code=201)
def create_account(payload: AccountCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    acc = TradingAccount(**payload.model_dump(), user_id=user.id)
    db.add(acc); db.commit(); db.refresh(acc)
    return acc

@app.get("/api/v1/accounts")
def list_accounts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(TradingAccount).filter(TradingAccount.user_id == user.id).all()

@app.post("/api/v1/trades", status_code=201)
def ingest_trade(payload: TradeCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _get_owned_account(payload.account_id, user, db)
    data = payload.model_dump()
    if not data.get("closed_at"):
        data["closed_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    trade = Trade(**data)
    db.add(trade); db.commit(); db.refresh(trade)
    return trade

@app.post("/api/v1/accounts/{account_id}/upload-report", status_code=201)
async def upload_broker_report(account_id: int, file: UploadFile = File(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _get_owned_account(account_id, user, db)
    trades_data = parse_broker_report(file.filename or "report.csv", await file.read())
    if not trades_data:
        raise HTTPException(status_code=400, detail="No valid closed BUY/SELL trades detected.")
    existing = db.query(Trade).filter(Trade.account_id == account_id).all()
    existing_map = {(t.symbol, t.direction, round(t.lot_size, 4), round(t.entry_price, 5), round(t.exit_price, 5), round(t.profit, 2)): t for t in existing}
    added, updated = 0, 0
    for item in trades_data:
        key = (item["symbol"], item["direction"], round(item["lot_size"], 4), round(item["entry_price"], 5), round(item["exit_price"], 5), round(item["profit"], 2))
        if key in existing_map:
            t = existing_map[key]
            t.closed_at = item.get("closed_at", t.closed_at)
            t.session = item.get("session", t.session)
            t.day_of_week = item.get("day_of_week", t.day_of_week)
            updated += 1
        else:
            db.add(Trade(account_id=account_id, **item))
            added += 1
    db.commit()
    return {"imported_count": added, "updated_count": updated, "filename": file.filename}

@app.get("/api/v1/accounts/{account_id}/trades")
def list_account_trades(account_id: int, start_date: Optional[str] = None, end_date: Optional[str] = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _get_owned_account(account_id, user, db)
    return _filter_trades(db.query(Trade).filter(Trade.account_id == account_id).all(), start_date, end_date)

@app.delete("/api/v1/trades/{trade_id}")
def delete_trade(trade_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    trade = db.query(Trade).join(TradingAccount).filter(Trade.id == trade_id, TradingAccount.user_id == user.id).first()
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    db.delete(trade); db.commit()
    return {"deleted": True, "id": trade_id}

@app.get("/api/v1/accounts/{account_id}/analytics")
def get_analytics(account_id: int, start_date: Optional[str] = None, end_date: Optional[str] = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    acc = _get_owned_account(account_id, user, db)
    filtered = _filter_trades(acc.trades, start_date, end_date)
    return {"account": acc.name, "broker": acc.broker, **calculate_account_metrics(filtered, acc.initial_balance)}

@app.post("/api/v1/accounts/{account_id}/ask-ai")
def ask_custom_analytics(account_id: int, payload: AskQuery, start_date: Optional[str] = None, end_date: Optional[str] = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    acc = _get_owned_account(account_id, user, db)
    filtered = _filter_trades(acc.trades, start_date, end_date)
    return answer_custom_analytics_query(payload.question, filtered)

@app.post("/api/v1/accounts/{account_id}/ai-audit")
def run_ai_audit(account_id: int, start_date: Optional[str] = None, end_date: Optional[str] = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    acc = _get_owned_account(account_id, user, db)
    filtered = _filter_trades(acc.trades, start_date, end_date)
    return generate_ai_trade_audit(acc.name, calculate_account_metrics(filtered, acc.initial_balance), filtered)
