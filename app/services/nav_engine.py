"""
NAV (Net Asset Value) Calculation Engine
"""
import logging
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple
from decimal import Decimal, ROUND_DOWN
from app.config import get_settings
from app.models.database import NAVHistory, PortfolioSnapshot

logger = logging.getLogger(__name__)
settings = get_settings()


class NAVEngine:
    """
    NAV Calculation Engine for Buy & Hold Portfolio
    
    Portfolio Configuration:
    - Initial Capital: 100,000,000 IDR
    - Starting NAV: 1000 IDR
    - Allocation: 50% BTC, 30% ETH, 20% SOL
    - Start Date: January 6, 2026
    """
    
    def __init__(self):
        self.initial_capital = settings.initial_capital
        self.starting_nav = settings.starting_nav
        self.start_date = datetime.strptime(settings.start_date, "%Y-%m-%d").date()
        
        # Allocation percentages
        self.allocation = {
            'btc': settings.allocation_btc,  # 50%
            'eth': settings.allocation_eth,  # 30%
            'sol': settings.allocation_sol,   # 20%
        }
        
        # Initial holdings (calculated on first run)
        self._holdings: Optional[Dict[str, float]] = None
        self._initial_prices: Optional[Dict[str, float]] = None
        self._initial_value: Optional[float] = None
    
    def calculate_initial_holdings(self, prices: Dict[str, float]) -> Dict[str, float]:
        """
        Calculate initial holdings based on allocation
        
        Args:
            prices: Dict of symbol -> price in IDR
            
        Returns:
            Dict of symbol -> quantity held
        """
        holdings = {}
        
        for symbol, allocation_pct in self.allocation.items():
            price = prices.get(symbol)
            if price and price > 0:
                allocation_amount = self.initial_capital * allocation_pct
                holdings[symbol] = allocation_amount / price
            else:
                holdings[symbol] = 0
        
        self._holdings = holdings
        self._initial_prices = prices.copy()
        self._initial_value = self.initial_capital
        
        return holdings
    
    def calculate_portfolio_value(
        self, 
        holdings: Dict[str, float], 
        prices: Dict[str, float]
    ) -> float:
        """
        Calculate total portfolio value given holdings and prices
        
        Args:
            holdings: Dict of symbol -> quantity
            prices: Dict of symbol -> price in IDR
            
        Returns:
            Total portfolio value in IDR
        """
        total_value = 0.0
        
        for symbol, quantity in holdings.items():
            price = prices.get(symbol, 0)
            total_value += quantity * price
        
        return total_value
    
    def calculate_nav(
        self, 
        current_value: float,
        initial_value: Optional[float] = None
    ) -> float:
        """
        Calculate NAV based on portfolio value
        
        NAV = Starting_NAV × (Current_Value / Initial_Value)
        
        Args:
            current_value: Current portfolio value in IDR
            initial_value: Initial portfolio value (defaults to self._initial_value)
            
        Returns:
            NAV value
        """
        if initial_value is None:
            initial_value = self._initial_value or self.initial_capital
        
        if initial_value == 0:
            return 0.0
        
        nav = self.starting_nav * (current_value / initial_value)
        return round(nav, 4)
    
    def calculate_nav_change_pct(
        self, 
        current_nav: float, 
        initial_nav: Optional[float] = None
    ) -> float:
        """
        Calculate NAV change percentage
        
        Args:
            current_nav: Current NAV value
            initial_nav: Initial NAV value (defaults to starting_nav)
            
        Returns:
            Change percentage
        """
        if initial_nav is None:
            initial_nav = self.starting_nav
        
        if initial_nav == 0:
            return 0.0
        
        change_pct = ((current_nav - initial_nav) / initial_nav) * 100
        return round(change_pct, 4)
    
    def calculate_allocation_value(
        self,
        holdings: Dict[str, float],
        prices: Dict[str, float]
    ) -> Dict[str, Dict[str, float]]:
        """
        Calculate value and percentage allocation for each asset
        
        Args:
            holdings: Dict of symbol -> quantity
            prices: Dict of symbol -> price in IDR
            
        Returns:
            Dict with value and percentage for each symbol
        """
        total_value = self.calculate_portfolio_value(holdings, prices)
        allocation_details = {}
        
        for symbol, quantity in holdings.items():
            price = prices.get(symbol, 0)
            value = quantity * price
            pct = (value / total_value * 100) if total_value > 0 else 0
            
            allocation_details[symbol] = {
                'quantity': quantity,
                'price': price,
                'value': value,
                'allocation_pct': round(pct, 2)
            }
        
        return allocation_details
    
    def get_portfolio_snapshot(
        self,
        holdings: Dict[str, float],
        prices: Dict[str, float]
    ) -> Dict:
        """
        Get complete portfolio snapshot with all metrics
        
        Args:
            holdings: Dict of symbol -> quantity
            prices: Dict of symbol -> price in IDR
            
        Returns:
            Complete portfolio data
        """
        total_value = self.calculate_portfolio_value(holdings, prices)
        current_nav = self.calculate_nav(total_value)
        nav_change_pct = self.calculate_nav_change_pct(current_nav)
        allocation_details = self.calculate_allocation_value(holdings, prices)
        
        return {
            'portfolio_id': 'buy_hold_btc_eth_sol',
            'start_date': self.start_date,
            'current_date': date.today(),
            'initial_capital': self.initial_capital,
            'starting_nav': self.starting_nav,
            'current_nav': current_nav,
            'nav_change_pct': nav_change_pct,
            'total_value_idr': round(total_value, 2),
            'holdings': holdings,
            'allocation': allocation_details,
            'prices': prices
        }
    
    def get_holdings_from_snapshot(
        self,
        snapshot: PortfolioSnapshot
    ) -> Dict[str, float]:
        """
        Extract holdings from a portfolio snapshot
        
        Args:
            snapshot: PortfolioSnapshot database object
            
        Returns:
            Holdings dict
        """
        return {
            'btc': snapshot.btc_quantity,
            'eth': snapshot.eth_quantity,
            'sol': snapshot.sol_quantity
        }
    
    def create_nav_history_record(
        self,
        nav_date: date,
        holdings: Dict[str, float],
        prices: Dict[str, float],
        nav_value: float
    ) -> NAVHistory:
        """
        Create a NAVHistory record object
        
        Args:
            nav_date: Date for the record
            holdings: Current holdings
            prices: Current prices
            nav_value: Calculated NAV value
            
        Returns:
            NAVHistory object ready for database insertion
        """
        total_value = self.calculate_portfolio_value(holdings, prices)
        initial_nav = self.starting_nav
        nav_change_pct = self.calculate_nav_change_pct(nav_value, initial_nav)
        
        return NAVHistory(
            date=nav_date,
            nav_value=nav_value,
            btc_holdings=holdings.get('btc', 0),
            eth_holdings=holdings.get('eth', 0),
            sol_holdings=holdings.get('sol', 0),
            total_value_idr=total_value,
            btc_price=prices.get('btc'),
            eth_price=prices.get('eth'),
            sol_price=prices.get('sol'),
            nav_change_pct=nav_change_pct
        )
    
    def calculate_performance(
        self,
        current_prices: Dict[str, float],
        initial_prices: Optional[Dict[str, float]] = None
    ) -> Dict[str, float]:
        """
        Calculate performance percentage for each asset
        
        Args:
            current_prices: Current prices
            initial_prices: Initial prices (from start date)
            
        Returns:
            Dict of symbol -> performance percentage
        """
        if initial_prices is None:
            initial_prices = self._initial_prices
        
        performance = {}
        
        for symbol in ['btc', 'eth', 'sol']:
            current = current_prices.get(symbol)
            initial = initial_prices.get(symbol) if initial_prices else None
            
            if current and initial and initial > 0:
                perf_pct = ((current - initial) / initial) * 100
                performance[symbol] = round(perf_pct, 4)
            else:
                performance[symbol] = 0.0
        
        return performance


def get_nav_engine() -> NAVEngine:
    """Get NAV engine instance"""
    return NAVEngine()
