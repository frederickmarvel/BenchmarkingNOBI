"""
Pydantic schemas for API request/response models
"""
from pydantic import BaseModel, Field
from datetime import date, datetime
from typing import Optional, List
from enum import Enum


class CryptoSymbol(str, Enum):
    """Supported cryptocurrency symbols"""
    BTC = "btc"
    ETH = "eth"
    SOL = "sol"


# ============ Price Data Schemas ============

class PriceDataBase(BaseModel):
    """Base price data schema"""
    symbol: CryptoSymbol
    date: date
    close_price: float


class PriceDataResponse(PriceDataBase):
    """Price data response schema"""
    id: int
    open_price: Optional[float] = None
    high_price: Optional[float] = None
    low_price: Optional[float] = None
    volume: Optional[float] = None
    
    class Config:
        from_attributes = True


class PriceDataCreate(PriceDataBase):
    """Schema for creating price data"""
    open_price: Optional[float] = None
    high_price: Optional[float] = None
    low_price: Optional[float] = None
    volume: Optional[float] = None


# ============ Holdings Schemas ============

class HoldingDetail(BaseModel):
    """Individual holding details"""
    symbol: CryptoSymbol
    quantity: float
    price_idr: float
    value_idr: float
    allocation_pct: float


class HoldingsResponse(BaseModel):
    """Portfolio holdings response"""
    snapshot_date: date
    btc_quantity: float
    eth_quantity: float
    sol_quantity: float
    total_value_idr: float
    holdings: List[HoldingDetail]


# ============ NAV Schemas ============

class NAVResponse(BaseModel):
    """NAV (Net Asset Value) response schema"""
    portfolio_id: str = "buy_hold_btc_eth_sol"
    start_date: date
    current_date: date
    initial_nav: float
    current_nav: float
    nav_change_pct: float
    total_value_idr: float
    btc_holdings: float
    eth_holdings: float
    sol_holdings: float
    allocation_btc: float = 0.50
    allocation_eth: float = 0.30
    allocation_sol: float = 0.20
    
    class Config:
        from_attributes = True


class NAVHistoryItem(BaseModel):
    """Individual NAV history item"""
    date: date
    nav_value: float
    nav_change_pct: Optional[float] = None
    btc_price: Optional[float] = None
    eth_price: Optional[float] = None
    sol_price: Optional[float] = None
    btc_holdings: float
    eth_holdings: float
    sol_holdings: float
    total_value_idr: float
    
    class Config:
        from_attributes = True


class NAVHistoryResponse(BaseModel):
    """NAV history response schema"""
    portfolio_id: str = "buy_hold_btc_eth_sol"
    start_date: date
    current_date: date
    initial_nav: float
    current_nav: float
    total_change_pct: float
    history: List[NAVHistoryItem]


# ============ Portfolio Schemas ============

class PortfolioSummary(BaseModel):
    """Full portfolio summary"""
    portfolio_id: str = "buy_hold_btc_eth_sol"
    start_date: date
    initial_capital: float
    starting_nav: float
    current_date: date
    current_nav: float
    nav_change_pct: float
    nav_change_idr: float
    total_value_idr: float
    initial_value_idr: float
    
    # Allocation breakdown
    allocation_btc_pct: float = 50.0
    allocation_eth_pct: float = 30.0
    allocation_sol_pct: float = 20.0
    
    # Holdings
    btc_quantity: float
    btc_value_idr: float
    btc_current_price: Optional[float] = None
    
    eth_quantity: float
    eth_value_idr: float
    eth_current_price: Optional[float] = None
    
    sol_quantity: float
    sol_value_idr: float
    sol_current_price: Optional[float] = None
    
    # Performance metrics
    btc_performance_pct: Optional[float] = None
    eth_performance_pct: Optional[float] = None
    sol_performance_pct: Optional[float] = None


# ============ API Response Wrappers ============

class ApiResponse(BaseModel):
    """Generic API response wrapper"""
    success: bool = True
    message: str = "Success"
    data: Optional[dict] = None


class ErrorResponse(BaseModel):
    """Error response schema"""
    success: bool = False
    error: str
    error_code: Optional[str] = None


# ============ Price Fetch Schemas ============

class PriceFetchRequest(BaseModel):
    """Request to manually fetch prices"""
    symbols: Optional[List[CryptoSymbol]] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class PriceFetchResponse(BaseModel):
    """Response from price fetch operation"""
    success: bool
    message: str
    records_fetched: int
    last_updated: Optional[datetime] = None


# ============ Health Check ============

class HealthCheck(BaseModel):
    """Health check response"""
    status: str
    database: str
    last_price_update: Optional[datetime] = None
    version: str = "1.0.0"
