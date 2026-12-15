from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class TradingAccount(Base):
    __tablename__ = "trading_accounts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)          # e.g., "Steel Live #1" or "Velvet Scalper"
    broker = Column(String, nullable=False)        # e.g., "IC Markets"
    initial_balance = Column(Float, default=10000.0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    trades = relationship("Trade", back_populates="account", cascade="all, delete-orphan")

class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("trading_accounts.id"), index=True, nullable=False)
    symbol = Column(String, index=True, nullable=False)   # e.g., "EURUSD", "XAUUSD"
    direction = Column(String, nullable=False)            # "BUY" or "SELL"
    lot_size = Column(Float, nullable=False)
    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float, nullable=False)
    profit = Column(Float, nullable=False)                # Net PnL in account currency
    closed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    account = relationship("TradingAccount", back_populates="trades")