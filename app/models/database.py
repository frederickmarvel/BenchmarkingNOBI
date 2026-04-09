"""
SQLAlchemy database models
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Date, Index, Enum
from sqlalchemy.sql import func
from app.database import Base
import enum


class CryptoSymbol(str, enum.Enum):
    """Supported cryptocurrency symbols"""
    BTC = "btc"
    ETH = "eth"
    SOL = "sol"


class PriceData(Base):
    """Daily price data for cryptocurrencies"""
    __tablename__ = "price_data"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(10), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    open_price = Column(Float, nullable=True)
    high_price = Column(Float, nullable=True)
    low_price = Column(Float, nullable=True)
    close_price = Column(Float, nullable=False)
    volume = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    __table_args__ = (
        Index('idx_symbol_date', 'symbol', 'date', unique=True),
        Index('idx_date', 'date'),
    )
    
    def __repr__(self):
        return f"<PriceData(symbol={self.symbol}, date={self.date}, close={self.close_price})>"


class PortfolioSnapshot(Base):
    """Portfolio holdings snapshot at initialization"""
    __tablename__ = "portfolio_snapshots"
    
    id = Column(Integer, primary_key=True, index=True)
    snapshot_date = Column(Date, nullable=False, unique=True)
    btc_quantity = Column(Float, nullable=False, default=0)
    eth_quantity = Column(Float, nullable=False, default=0)
    sol_quantity = Column(Float, nullable=False, default=0)
    total_value_idr = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<PortfolioSnapshot(date={self.snapshot_date}, value={self.total_value_idr})>"


class NAVHistory(Base):
    """NAV (Net Asset Value) history tracking"""
    __tablename__ = "nav_history"
    
    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, unique=True, index=True)
    nav_value = Column(Float, nullable=False)
    btc_holdings = Column(Float, nullable=False)
    eth_holdings = Column(Float, nullable=False)
    sol_holdings = Column(Float, nullable=False)
    total_value_idr = Column(Float, nullable=False)
    btc_price = Column(Float, nullable=True)
    eth_price = Column(Float, nullable=True)
    sol_price = Column(Float, nullable=True)
    nav_change_pct = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<NAVHistory(date={self.date}, nav={self.nav_value})>"
