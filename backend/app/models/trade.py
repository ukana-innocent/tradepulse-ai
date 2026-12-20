from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class TradingAccount(Base):
    __tablename__ = "trading_accounts"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    broker = Column(String, nullable=False)
    initial_balance = Column(Float, default=10000.0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    trades = relationship("Trade", back_populates="account", cascade="all, delete-orphan")

class Trade(Base):
    __tablename__ = "trades"
    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("trading_accounts.id"), nullable=False)
    symbol = Column(String, nullable=False, index=True)
    direction = Column(String, nullable=False)
    lot_size = Column(Float, nullable=False)
    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float, nullable=False)
    profit = Column(Float, nullable=False)
    closed_at = Column(String, default=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%d"), index=True)
    session = Column(String, default="London", index=True)
    day_of_week = Column(String, default="Wednesday", index=True)
    account = relationship("TradingAccount", back_populates="trades")
