"""
Data Fetcher Service - Fetches and stores cryptocurrency prices
"""
import logging
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from app.services.indodax import IndodaxClient, MockIndodaxClient, get_indodax_client, IndodaxAPIError
from app.services.nav_engine import NAVEngine, get_nav_engine
from app.models.database import PriceData, NAVHistory, PortfolioSnapshot
from app.repositories.price_repo import PriceRepository

logger = logging.getLogger(__name__)

# Supported symbols
SUPPORTED_SYMBOLS = ['btc', 'eth', 'sol']


class DataFetcherService:
    """
    Service for fetching cryptocurrency prices from Indodax
    and storing them in the database
    """
    
    def __init__(self, db: Session, use_mock: bool = False):
        self.db = db
        self.indodax = get_indodax_client(use_mock=use_mock)
        self.nav_engine = get_nav_engine()
        self.price_repo = PriceRepository(db)
    
    def fetch_current_prices(self) -> Dict[str, float]:
        """
        Fetch current prices for all supported symbols
        
        Returns:
            Dict of symbol -> price in IDR
        """
        prices = {}
        for symbol in SUPPORTED_SYMBOLS:
            try:
                price = self.indodax.get_price(symbol)
                prices[symbol] = float(price)
                logger.info(f"Fetched {symbol.upper()} price: {price:,.0f} IDR")
            except IndodaxAPIError as e:
                logger.error(f"Failed to fetch {symbol} price: {e}")
                prices[symbol] = None
        
        return prices
    
    def fetch_and_store_today_prices(self) -> int:
        """
        Fetch current prices and store them as today's prices
        
        Returns:
            Number of records stored
        """
        today = date.today()
        prices = self.fetch_current_prices()
        records_count = 0
        
        for symbol, price in prices.items():
            if price:
                ticker = self.indodax.get_daily_prices(symbol)
                ticker_data = ticker.get('ticker', {})
                
                # Parse ticker data
                price_record = PriceData(
                    symbol=symbol,
                    date=today,
                    close_price=price,
                    high_price=float(ticker_data.get('high', 0)),
                    low_price=float(ticker_data.get('low', 0)),
                    volume=float(ticker_data.get(f'vol_{symbol}', 0)) if symbol != 'btc' 
                            else float(ticker_data.get('vol_btc', 0))
                )
                
                # Upsert the record
                self.price_repo.upsert_price(price_record)
                records_count += 1
        
        return records_count
    
    def fetch_historical_prices(
        self, 
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> int:
        """
        Fetch historical prices (note: this uses current ticker data)
        
        For true historical data, you would need:
        1. A historical data provider (e.g., CoinGecko)
        2. Or a scheduled daily snapshot job
        
        Args:
            start_date: Start date for fetching
            end_date: End date for fetching
            
        Returns:
            Number of records processed
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=1)
        if end_date is None:
            end_date = date.today()
        
        prices = self.fetch_current_prices()
        records_count = 0
        
        # Note: In production, you would iterate through each date
        # and either fetch from a historical API or use pre-stored data
        for symbol, price in prices.items():
            if price:
                price_record = PriceData(
                    symbol=symbol,
                    date=end_date,
                    close_price=price,
                    high_price=price * 1.01,  # Placeholder
                    low_price=price * 0.99,   # Placeholder
                    volume=0
                )
                self.price_repo.upsert_price(price_record)
                records_count += 1
        
        return records_count
    
    def initialize_portfolio(
        self, 
        snapshot_date: Optional[date] = None,
        use_mock_prices: bool = False
    ) -> Dict:
        """
        Initialize portfolio with holdings based on allocation
        
        Args:
            snapshot_date: Date to initialize portfolio
            use_mock_prices: Use mock prices for initialization
            
        Returns:
            Portfolio initialization details
        """
        if snapshot_date is None:
            snapshot_date = self.nav_engine.start_date
        
        # Fetch prices for initialization date
        if use_mock_prices:
            mock_client = MockIndodaxClient()
            prices = mock_client.get_prices(SUPPORTED_SYMBOLS)
        else:
            prices = self.fetch_current_prices()
        
        # Calculate initial holdings
        holdings = self.nav_engine.calculate_initial_holdings(prices)
        
        # Calculate total value
        total_value = self.nav_engine.calculate_portfolio_value(holdings, prices)
        
        # Store portfolio snapshot
        snapshot = PortfolioSnapshot(
            snapshot_date=snapshot_date,
            btc_quantity=holdings['btc'],
            eth_quantity=holdings['eth'],
            sol_quantity=holdings['sol'],
            total_value_idr=total_value
        )
        
        # Check if snapshot already exists
        existing = self.price_repo.get_portfolio_snapshot(snapshot_date)
        if existing:
            logger.info(f"Portfolio snapshot already exists for {snapshot_date}")
            return {
                'snapshot': existing,
                'holdings': holdings,
                'prices': prices
            }
        
        self.db.add(snapshot)
        self.db.commit()
        self.db.refresh(snapshot)
        
        logger.info(f"Portfolio initialized on {snapshot_date}")
        logger.info(f"Holdings: BTC={holdings['btc']:.8f}, ETH={holdings['eth']:.8f}, SOL={holdings['sol']:.8f}")
        
        return {
            'snapshot': snapshot,
            'holdings': holdings,
            'prices': prices
        }
    
    def update_nav(self, nav_date: Optional[date] = None) -> Optional[NAVHistory]:
        """
        Update NAV for a specific date
        
        Args:
            nav_date: Date to update NAV (defaults to today)
            
        Returns:
            NAVHistory record or None
        """
        if nav_date is None:
            nav_date = date.today()
        
        # Get portfolio snapshot
        snapshot = self.price_repo.get_portfolio_snapshot(self.nav_engine.start_date)
        if not snapshot:
            logger.warning("Portfolio not initialized. Run initialize_portfolio first.")
            return None
        
        holdings = self.nav_engine.get_holdings_from_snapshot(snapshot)
        
        # Get current prices
        prices = {}
        for symbol in SUPPORTED_SYMBOLS:
            price_record = self.price_repo.get_price_by_date(symbol, nav_date)
            if price_record:
                prices[symbol] = price_record.close_price
            else:
                # Fetch current price as fallback
                try:
                    prices[symbol] = self.indodax.get_price(symbol)
                except IndodaxAPIError:
                    prices[symbol] = 0
        
        # Calculate NAV
        total_value = self.nav_engine.calculate_portfolio_value(holdings, prices)
        nav_value = self.nav_engine.calculate_nav(total_value)
        
        # Create NAV history record
        nav_record = self.nav_engine.create_nav_history_record(
            nav_date=nav_date,
            holdings=holdings,
            prices=prices,
            nav_value=nav_value
        )
        
        # Upsert NAV record
        existing_nav = self.price_repo.get_nav_history(nav_date)
        if existing_nav:
            # Update existing
            for key, value in {
                'nav_value': nav_record.nav_value,
                'btc_price': nav_record.btc_price,
                'eth_price': nav_record.eth_price,
                'sol_price': nav_record.sol_price,
                'total_value_idr': nav_record.total_value_idr,
                'nav_change_pct': nav_record.nav_change_pct
            }.items():
                setattr(existing_nav, key, value)
            self.db.commit()
            nav_record = existing_nav
        else:
            self.db.add(nav_record)
            self.db.commit()
            self.db.refresh(nav_record)
        
        logger.info(f"NAV updated for {nav_date}: {nav_value:.4f} (Change: {nav_record.nav_change_pct:+.2f}%)")
        
        return nav_record
    
    def get_latest_prices(self) -> Dict[str, Optional[float]]:
        """
        Get latest stored prices for all symbols
        
        Returns:
            Dict of symbol -> latest price
        """
        prices = {}
        for symbol in SUPPORTED_SYMBOLS:
            price_record = self.price_repo.get_latest_price(symbol)
            prices[symbol] = price_record.close_price if price_record else None
        return prices


def get_data_fetcher_service(db: Session, use_mock: bool = False) -> DataFetcherService:
    """
    Factory function to create DataFetcherService
    
    Args:
        db: Database session
        use_mock: Use mock Indodax client
        
    Returns:
        DataFetcherService instance
    """
    return DataFetcherService(db, use_mock=use_mock)
