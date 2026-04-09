"""
Benchmark API Routes
"""
import logging
from datetime import date, datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.schemas import (
    NAVResponse, NAVHistoryResponse, NAVHistoryItem,
    PortfolioSummary, PriceDataResponse, PriceFetchResponse,
    HealthCheck, ErrorResponse
)
from app.services.nav_engine import NAVEngine, get_nav_engine
from app.services.data_fetcher import DataFetcherService, get_data_fetcher_service
from app.repositories.price_repo import PriceRepository

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["benchmark"])


# ============ Portfolio Summary Endpoint ============

@router.get(
    "/benchmark/portfolio",
    response_model=PortfolioSummary,
    summary="Get Portfolio Summary",
    description="Get complete portfolio summary with current NAV and holdings"
)
def get_portfolio_summary(
    target_date: Optional[date] = Query(
        None, 
        description="Target date for portfolio (defaults to today)"
    ),
    db: Session = Depends(get_db)
):
    """
    Get complete portfolio summary including:
    - Current NAV value
    - Holdings breakdown (BTC, ETH, SOL)
    - Performance metrics
    - NAV change since inception
    """
    nav_engine = get_nav_engine()
    price_repo = PriceRepository(db)
    
    # Get target date
    if target_date is None:
        target_date = date.today()
    
    # Get portfolio snapshot (initial holdings)
    snapshot = price_repo.get_portfolio_snapshot(nav_engine.start_date)
    if not snapshot:
        raise HTTPException(
            status_code=404,
            detail="Portfolio not initialized. Please run initialization first."
        )
    
    # Get holdings
    holdings = nav_engine.get_holdings_from_snapshot(snapshot)
    
    # Get prices for target date
    prices = price_repo.get_all_prices_for_date(target_date)
    
    # If no prices for target date, use latest available
    if not any(prices.values()):
        prices = {}
        for symbol in ['btc', 'eth', 'sol']:
            latest = price_repo.get_latest_price(symbol)
            prices[symbol] = latest.close_price if latest else 0
    
    # Calculate values
    total_value = nav_engine.calculate_portfolio_value(holdings, prices)
    current_nav = nav_engine.calculate_nav(total_value)
    nav_change_pct = nav_engine.calculate_nav_change_pct(current_nav)
    
    # Calculate individual asset values
    btc_value = holdings['btc'] * prices.get('btc', 0)
    eth_value = holdings['eth'] * prices.get('eth', 0)
    sol_value = holdings['sol'] * prices.get('sol', 0)
    
    # Calculate performance
    performance = nav_engine.calculate_performance(prices)
    
    # Get initial prices for performance calculation
    initial_prices = {}
    for symbol in ['btc', 'eth', 'sol']:
        initial_price = price_repo.get_price_by_date(symbol, nav_engine.start_date)
        if initial_price:
            initial_prices[symbol] = initial_price.close_price
    
    btc_perf = None
    eth_perf = None
    sol_perf = None
    
    if initial_prices.get('btc') and prices.get('btc'):
        btc_perf = ((prices['btc'] - initial_prices['btc']) / initial_prices['btc']) * 100
    if initial_prices.get('eth') and prices.get('eth'):
        eth_perf = ((prices['eth'] - initial_prices['eth']) / initial_prices['eth']) * 100
    if initial_prices.get('sol') and prices.get('sol'):
        sol_perf = ((prices['sol'] - initial_prices['sol']) / initial_prices['sol']) * 100
    
    return PortfolioSummary(
        portfolio_id="buy_hold_btc_eth_sol",
        start_date=nav_engine.start_date,
        initial_capital=nav_engine.initial_capital,
        starting_nav=nav_engine.starting_nav,
        current_date=target_date,
        current_nav=current_nav,
        nav_change_pct=round(nav_change_pct, 4),
        nav_change_idr=round((current_nav - nav_engine.starting_nav) * 100, 2),  # Per unit
        total_value_idr=round(total_value, 2),
        initial_value_idr=nav_engine.initial_capital,
        allocation_btc_pct=50.0,
        allocation_eth_pct=30.0,
        allocation_sol_pct=20.0,
        btc_quantity=holdings['btc'],
        btc_value_idr=round(btc_value, 2),
        btc_current_price=prices.get('btc'),
        eth_quantity=holdings['eth'],
        eth_value_idr=round(eth_value, 2),
        eth_current_price=prices.get('eth'),
        sol_quantity=holdings['sol'],
        sol_value_idr=round(sol_value, 2),
        sol_current_price=prices.get('sol'),
        btc_performance_pct=round(btc_perf, 4) if btc_perf else None,
        eth_performance_pct=round(eth_perf, 4) if eth_perf else None,
        sol_performance_pct=round(sol_perf, 4) if sol_perf else None
    )


# ============ NAV History Endpoint ============

@router.get(
    "/benchmark/history",
    response_model=NAVHistoryResponse,
    summary="Get NAV History",
    description="Get historical NAV data for the last 180 days"
)
def get_nav_history(
    days: int = Query(
        180, 
        ge=1, 
        le=365, 
        description="Number of days of history (max 365)"
    ),
    db: Session = Depends(get_db)
):
    """
    Get NAV history for the specified number of days
    """
    nav_engine = get_nav_engine()
    price_repo = PriceRepository(db)
    
    end_date = date.today()
    start_date = end_date - timedelta(days=days)
    
    # Get NAV history from database
    nav_records = price_repo.get_nav_history(
        start_date=start_date,
        end_date=end_date,
        limit=days
    )
    
    # If no records, calculate on the fly
    if not nav_records:
        # Get portfolio snapshot
        snapshot = price_repo.get_portfolio_snapshot(nav_engine.start_date)
        if not snapshot:
            raise HTTPException(
                status_code=404,
                detail="Portfolio not initialized. Please run initialization first."
            )
        
        holdings = nav_engine.get_holdings_from_snapshot(snapshot)
        
        # Generate history from price data
        price_records = price_repo.get_price_history(
            'btc',
            start_date=start_date,
            end_date=end_date
        )
        
        history_items = []
        for price in price_records:
            prices = price_repo.get_all_prices_for_date(price.date)
            total_value = nav_engine.calculate_portfolio_value(holdings, prices)
            nav_value = nav_engine.calculate_nav(total_value)
            nav_change_pct = nav_engine.calculate_nav_change_pct(nav_value)
            
            history_items.append(NAVHistoryItem(
                date=price.date,
                nav_value=nav_value,
                nav_change_pct=round(nav_change_pct, 4),
                btc_price=prices.get('btc'),
                eth_price=prices.get('eth'),
                sol_price=prices.get('sol'),
                btc_holdings=holdings['btc'],
                eth_holdings=holdings['eth'],
                sol_holdings=holdings['sol'],
                total_value_idr=round(total_value, 2)
            ))
        
        history_items.reverse()  # Oldest first
    else:
        history_items = [
            NAVHistoryItem(
                date=record.date,
                nav_value=record.nav_value,
                nav_change_pct=record.nav_change_pct,
                btc_price=record.btc_price,
                eth_price=record.eth_price,
                sol_price=record.sol_price,
                btc_holdings=record.btc_holdings,
                eth_holdings=record.eth_holdings,
                sol_holdings=record.sol_holdings,
                total_value_idr=record.total_value_idr
            )
            for record in reversed(nav_records)  # Oldest first
        ]
    
    # Calculate current NAV
    latest_nav = history_items[-1] if history_items else None
    current_nav = latest_nav.nav_value if latest_nav else nav_engine.starting_nav
    total_change_pct = nav_engine.calculate_nav_change_pct(current_nav)
    
    return NAVHistoryResponse(
        portfolio_id="buy_hold_btc_eth_sol",
        start_date=nav_engine.start_date,
        current_date=end_date,
        initial_nav=nav_engine.starting_nav,
        current_nav=current_nav,
        total_change_pct=round(total_change_pct, 4),
        history=history_items
    )


# ============ Current NAV Endpoint ============

@router.get(
    "/benchmark/nav",
    response_model=NAVResponse,
    summary="Get Current NAV",
    description="Get current NAV value"
)
def get_current_nav(
    db: Session = Depends(get_db)
):
    """Get current NAV value"""
    nav_engine = get_nav_engine()
    price_repo = PriceRepository(db)
    
    # Get portfolio snapshot
    snapshot = price_repo.get_portfolio_snapshot(nav_engine.start_date)
    if not snapshot:
        raise HTTPException(
            status_code=404,
            detail="Portfolio not initialized. Please run initialization first."
        )
    
    holdings = nav_engine.get_holdings_from_snapshot(snapshot)
    
    # Get latest prices
    prices = {}
    for symbol in ['btc', 'eth', 'sol']:
        latest = price_repo.get_latest_price(symbol)
        prices[symbol] = latest.close_price if latest else 0
    
    total_value = nav_engine.calculate_portfolio_value(holdings, prices)
    current_nav = nav_engine.calculate_nav(total_value)
    nav_change_pct = nav_engine.calculate_nav_change_pct(current_nav)
    
    return NAVResponse(
        portfolio_id="buy_hold_btc_eth_sol",
        start_date=nav_engine.start_date,
        current_date=date.today(),
        initial_nav=nav_engine.starting_nav,
        current_nav=current_nav,
        nav_change_pct=round(nav_change_pct, 4),
        total_value_idr=round(total_value, 2),
        btc_holdings=holdings['btc'],
        eth_holdings=holdings['eth'],
        sol_holdings=holdings['sol'],
        allocation_btc=0.50,
        allocation_eth=0.30,
        allocation_sol=0.20
    )


# ============ Price History Endpoint ============

@router.get(
    "/prices/{symbol}",
    response_model=List[PriceDataResponse],
    summary="Get Price History",
    description="Get historical price data for a specific cryptocurrency"
)
def get_price_history(
    symbol: str,
    days: int = Query(
        180, 
        ge=1, 
        le=365, 
        description="Number of days of history"
    ),
    db: Session = Depends(get_db)
):
    """Get price history for a cryptocurrency"""
    symbol = symbol.lower()
    
    if symbol not in ['btc', 'eth', 'sol']:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported symbol: {symbol}. Supported: btc, eth, sol"
        )
    
    price_repo = PriceRepository(db)
    end_date = date.today()
    start_date = end_date - timedelta(days=days)
    
    records = price_repo.get_price_history(
        symbol=symbol,
        start_date=start_date,
        end_date=end_date,
        limit=days
    )
    
    if not records:
        raise HTTPException(
            status_code=404,
            detail=f"No price data found for {symbol.upper()}"
        )
    
    return [
        PriceDataResponse(
            id=r.id,
            symbol=r.symbol,
            date=r.date,
            close_price=r.close_price,
            open_price=r.open_price,
            high_price=r.high_price,
            low_price=r.low_price,
            volume=r.volume
        )
        for r in records
    ]


# ============ Manual Price Fetch Endpoint ============

@router.post(
    "/prices/fetch",
    response_model=PriceFetchResponse,
    summary="Fetch Latest Prices",
    description="Manually trigger fetching of latest prices from Indodax"
)
def fetch_prices(
    use_mock: bool = Query(
        False,
        description="Use mock data instead of real API"
    ),
    db: Session = Depends(get_db)
):
    """Manually fetch latest prices from Indodax"""
    try:
        fetcher = get_data_fetcher_service(db, use_mock=use_mock)
        records_count = fetcher.fetch_and_store_today_prices()
        
        # Also update NAV
        fetcher.update_nav()
        
        return PriceFetchResponse(
            success=True,
            message=f"Successfully fetched {records_count} price records",
            records_fetched=records_count,
            last_updated=datetime.now()
        )
    except Exception as e:
        logger.error(f"Failed to fetch prices: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch prices: {str(e)}"
        )


# ============ Initialize Portfolio Endpoint ============

@router.post(
    "/benchmark/initialize",
    summary="Initialize Portfolio",
    description="Initialize portfolio with holdings based on current allocation"
)
def initialize_portfolio(
    use_mock: bool = Query(
        False,
        description="Use mock prices instead of real API"
    ),
    db: Session = Depends(get_db)
):
    """Initialize the portfolio with holdings"""
    try:
        fetcher = get_data_fetcher_service(db, use_mock=use_mock)
        result = fetcher.initialize_portfolio(use_mock_prices=use_mock)
        
        return {
            "success": True,
            "message": "Portfolio initialized successfully",
            "data": {
                "snapshot_date": result['snapshot'].snapshot_date,
                "holdings": result['holdings'],
                "prices": result['prices'],
                "total_value_idr": result['snapshot'].total_value_idr
            }
        }
    except Exception as e:
        logger.error(f"Failed to initialize portfolio: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to initialize portfolio: {str(e)}"
        )


# ============ Health Check Endpoint ============

@router.get(
    "/health",
    response_model=HealthCheck,
    summary="Health Check",
    description="Check application health status"
)
def health_check(db: Session = Depends(get_db)):
    """Health check endpoint"""
    try:
        # Check database connection
        price_repo = PriceRepository(db)
        last_update = price_repo.get_last_update_time()
        coverage = price_repo.get_data_coverage()
        
        # Check if portfolio is initialized
        nav_engine = get_nav_engine()
        snapshot = price_repo.get_portfolio_snapshot(nav_engine.start_date)
        
        return HealthCheck(
            status="healthy",
            database="connected",
            last_price_update=last_update,
            version="1.0.0"
        )
    except Exception as e:
        return HealthCheck(
            status="unhealthy",
            database="disconnected",
            last_price_update=None,
            version="1.0.0"
        )
