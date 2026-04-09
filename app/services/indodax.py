"""
Indodax API Client for fetching cryptocurrency prices
"""
import requests
import logging
from typing import Dict, Optional, List
from datetime import datetime, date
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class IndodaxAPIError(Exception):
    """Custom exception for Indodax API errors"""
    def __init__(self, message: str, error_code: Optional[str] = None):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


class IndodaxClient:
    """Client for interacting with Indodax Public API"""
    
    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or settings.indodax_base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Benchmarking-Engine/1.0',
            'Content-Type': 'application/json'
        })
    
    def _make_request(self, endpoint: str) -> Dict:
        """Make GET request to Indodax API"""
        url = f"{self.base_url}/{endpoint}"
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            if isinstance(data, dict) and data.get('success') == 0:
                error_msg = data.get('error', 'Unknown error')
                raise IndodaxAPIError(error_msg)
            
            return data
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {str(e)}")
            raise IndodaxAPIError(f"Request failed: {str(e)}")
    
    def get_ticker(self, pair: str) -> Dict:
        """
        Get ticker information for a specific trading pair
        
        Args:
            pair: Trading pair (e.g., 'btc_idr', 'eth_idr', 'sol_idr')
            
        Returns:
            dict: Ticker data including last price, high, low, volume, etc.
        """
        return self._make_request(f"ticker/{pair}")
    
    def get_ticker_all(self) -> Dict:
        """Get ticker information for all pairs"""
        return self._make_request("ticker_all")
    
    def get_server_time(self) -> Dict:
        """Get server time"""
        return self._make_request("server_time")
    
    def get_pairs(self) -> Dict:
        """Get available trading pairs"""
        return self._make_request("pairs")
    
    def get_price(self, symbol: str) -> float:
        """
        Get current price for a symbol in IDR
        
        Args:
            symbol: Crypto symbol (btc, eth, sol)
            
        Returns:
            float: Current price in IDR
        """
        pair = f"{symbol}_idr"
        ticker = self.get_ticker(pair)
        return float(ticker['ticker']['last'])
    
    def get_prices(self, symbols: List[str]) -> Dict[str, float]:
        """
        Get current prices for multiple symbols
        
        Args:
            symbols: List of crypto symbols
            
        Returns:
            dict: Symbol to price mapping
        """
        prices = {}
        for symbol in symbols:
            try:
                prices[symbol] = self.get_price(symbol)
            except IndodaxAPIError as e:
                logger.error(f"Failed to get price for {symbol}: {e}")
                prices[symbol] = None
        return prices
    
    def get_daily_prices(self, symbol: str) -> Dict:
        """
        Get daily ticker data for a symbol
        
        The ticker includes:
        - last: Last price
        - high: 24h high
        - low: 24h low
        - vol_{symbol}: 24h volume in coin
        - vol_idr: 24h volume in IDR
        - buy: Best bid
        - sell: Best ask
        
        Args:
            symbol: Crypto symbol (btc, eth, sol)
            
        Returns:
            dict: Daily ticker data
        """
        pair = f"{symbol}_idr"
        return self.get_ticker(pair)


class MockIndodaxClient:
    """
    Mock client for testing without API access
    Uses simulated prices for demonstration
    """
    
    def __init__(self):
        # Simulated base prices (as of early 2025)
        self.base_prices = {
            'btc': 1_500_000_000,   # 1.5 billion IDR per BTC
            'eth': 45_000_000,      # 45 million IDR per ETH
            'sol': 3_500_000,       # 3.5 million IDR per SOL
        }
        # Price variation factor (simulate market movement)
        self.variation = 0.05  # ±5% random variation
    
    def _get_varied_price(self, symbol: str) -> float:
        """Get price with slight random variation for realism"""
        import random
        base = self.base_prices.get(symbol, 0)
        variation_factor = 1 + random.uniform(-self.variation, self.variation)
        return base * variation_factor
    
    def get_ticker(self, pair: str) -> Dict:
        """Get mock ticker data"""
        symbol = pair.replace('_idr', '')
        price = self._get_varied_price(symbol)
        
        return {
            'ticker': {
                'last': str(price),
                'high': str(price * 1.02),
                'low': str(price * 0.98),
                'vol_btc' if symbol == 'btc' else f'vol_{symbol}': str(random.uniform(100, 1000)),
                'vol_idr': str(price * random.uniform(100, 1000)),
                'buy': str(price * 0.999),
                'sell': str(price * 1.001),
                'server_time': int(datetime.now().timestamp())
            }
        }
    
    def get_ticker_all(self) -> Dict:
        """Get all mock tickers"""
        tickers = {}
        for symbol in ['btc', 'eth', 'sol']:
            tickers[f'{symbol}_idr'] = self.get_ticker(f'{symbol}_idr')['ticker']
        return {'tickers': tickers}
    
    def get_price(self, symbol: str) -> float:
        """Get mock price"""
        return self._get_varied_price(symbol)
    
    def get_prices(self, symbols: List[str]) -> Dict[str, float]:
        """Get mock prices"""
        return {symbol: self._get_varied_price(symbol) for symbol in symbols}


def get_indodax_client(use_mock: bool = False) -> IndodaxClient:
    """
    Factory function to get Indodax client
    
    Args:
        use_mock: If True, returns mock client for testing
        
    Returns:
        IndodaxClient or MockIndodaxClient instance
    """
    if use_mock:
        return MockIndodaxClient()
    return IndodaxClient()
