"""
Price Repository - Data access layer for price and NAV data
"""
from datetime import date, datetime, timedelta
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from app.models.database import PriceData, NAVHistory, PortfolioSnapshot

# Supported symbols
SUPPORTED_SYMBOLS = ['btc', 'eth', 'sol']


class PriceRepository:
    """Repository for accessing price and NAV data"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ============ Price Data Methods ============
    
    def get_price_by_date(self, symbol: str, price_date: date) -> Optional[PriceData]:
        """
        Get price for a specific symbol and date
        
        Args:
            symbol: Crypto symbol (btc, eth, sol)
            price_date: Date to get price for
            
        Returns:
            PriceData record or None
        """
        return self.db.query(PriceData).filter(
            and_(
                PriceData.symbol == symbol,
                PriceData.date == price_date
            )
        ).first()
    
    def get_latest_price(self, symbol: str) -> Optional[PriceData]:
        """
        Get the latest price for a symbol
        
        Args:
            symbol: Crypto symbol
            
        Returns:
            Latest PriceData record or None
        """
        return self.db.query(PriceData).filter(
            PriceData.symbol == symbol
        ).order_by(desc(PriceData.date)).first()
    
    def get_price_history(
        self, 
        symbol: str, 
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        limit: Optional[int] = None
    ) -> List[PriceData]:
        """
        Get price history for a symbol
        
        Args:
            symbol: Crypto symbol
            start_date: Start date (defaults to 180 days ago)
            end_date: End date (defaults to today)
            limit: Maximum number of records
            
        Returns:
            List of PriceData records
        """
        query = self.db.query(PriceData).filter(PriceData.symbol == symbol)
        
        if end_date is None:
            end_date = date.today()
        query = query.filter(PriceData.date <= end_date)
        
        if start_date is None:
            start_date = end_date - timedelta(days=180)
        query = query.filter(PriceData.date >= start_date)
        
        query = query.order_by(desc(PriceData.date))
        
        if limit:
            query = query.limit(limit)
        
        return query.all()
    
    def get_all_prices_for_date(self, price_date: date) -> Dict[str, float]:
        """
        Get all prices for a specific date
        
        Args:
            price_date: Date to get prices for
            
        Returns:
            Dict of symbol -> price
        """
        prices = {}
        for symbol in SUPPORTED_SYMBOLS:
            record = self.get_price_by_date(symbol, price_date)
            prices[symbol] = record.close_price if record else None
        return prices
    
    def upsert_price(self, price_record: PriceData) -> PriceData:
        """
        Insert or update a price record
        
        Args:
            price_record: PriceData to upsert
            
        Returns:
            Updated PriceData record
        """
        existing = self.get_price_by_date(price_record.symbol, price_record.date)
        
        if existing:
            existing.close_price = price_record.close_price
            existing.high_price = price_record.high_price
            existing.low_price = price_record.low_price
            existing.volume = price_record.volume
            self.db.commit()
            self.db.refresh(existing)
            return existing
        else:
            self.db.add(price_record)
            self.db.commit()
            self.db.refresh(price_record)
            return price_record
    
    # ============ NAV History Methods ============
    
    def get_nav_history(
        self, 
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        limit: Optional[int] = None
    ) -> List[NAVHistory]:
        """
        Get NAV history
        
        Args:
            start_date: Start date
            end_date: End date
            limit: Maximum number of records
            
        Returns:
            List of NAVHistory records
        """
        query = self.db.query(NAVHistory)
        
        if end_date:
            query = query.filter(NAVHistory.date <= end_date)
        else:
            query = query.filter(NAVHistory.date <= date.today())
        
        if start_date:
            query = query.filter(NAVHistory.date >= start_date)
        
        query = query.order_by(desc(NAVHistory.date))
        
        if limit:
            query = query.limit(limit)
        
        return query.all()
    
    def get_nav_for_date(self, nav_date: date) -> Optional[NAVHistory]:
        """
        Get NAV for a specific date
        
        Args:
            nav_date: Date to get NAV for
            
        Returns:
            NAVHistory record or None
        """
        return self.db.query(NAVHistory).filter(
            NAVHistory.date == nav_date
        ).first()
    
    def get_latest_nav(self) -> Optional[NAVHistory]:
        """
        Get the latest NAV record
        
        Returns:
            Latest NAVHistory record or None
        """
        return self.db.query(NAVHistory).order_by(
            desc(NAVHistory.date)
        ).first()
    
    def upsert_nav(self, nav_record: NAVHistory) -> NAVHistory:
        """
        Insert or update a NAV record
        
        Args:
            nav_record: NAVHistory to upsert
            
        Returns:
            Updated NAVHistory record
        """
        existing = self.get_nav_for_date(nav_record.date)
        
        if existing:
            existing.nav_value = nav_record.nav_value
            existing.nav_change_pct = nav_record.nav_change_pct
            existing.total_value_idr = nav_record.total_value_idr
            existing.btc_price = nav_record.btc_price
            existing.eth_price = nav_record.eth_price
            existing.sol_price = nav_record.sol_price
            self.db.commit()
            self.db.refresh(existing)
            return existing
        else:
            self.db.add(nav_record)
            self.db.commit()
            self.db.refresh(nav_record)
            return nav_record
    
    # ============ Portfolio Snapshot Methods ============
    
    def get_portfolio_snapshot(self, snapshot_date: date) -> Optional[PortfolioSnapshot]:
        """
        Get portfolio snapshot for a date
        
        Args:
            snapshot_date: Date of the snapshot
            
        Returns:
            PortfolioSnapshot or None
        """
        return self.db.query(PortfolioSnapshot).filter(
            PortfolioSnapshot.snapshot_date == snapshot_date
        ).first()
    
    def get_all_snapshots(self) -> List[PortfolioSnapshot]:
        """
        Get all portfolio snapshots
        
        Returns:
            List of PortfolioSnapshot records
        """
        return self.db.query(PortfolioSnapshot).order_by(
            desc(PortfolioSnapshot.snapshot_date)
        ).all()
    
    # ============ Utility Methods ============
    
    def get_last_update_time(self) -> Optional[datetime]:
        """
        Get the timestamp of the last price update
        
        Returns:
            Datetime of last update or None
        """
        latest = self.db.query(PriceData).order_by(
            desc(PriceData.updated_at)
        ).first()
        return latest.updated_at if latest else None
    
    def get_data_coverage(self) -> Dict[str, Dict]:
        """
        Get data coverage information for each symbol
        
        Returns:
            Dict with date range info for each symbol
        """
        coverage = {}
        
        for symbol in SUPPORTED_SYMBOLS:
            oldest = self.db.query(PriceData).filter(
                PriceData.symbol == symbol
            ).order_by(PriceData.date).first()
            
            newest = self.db.query(PriceData).filter(
                PriceData.symbol == symbol
            ).order_by(desc(PriceData.date)).first()
            
            count = self.db.query(PriceData).filter(
                PriceData.symbol == symbol
            ).count()
            
            coverage[symbol] = {
                'oldest_date': oldest.date if oldest else None,
                'newest_date': newest.date if newest else None,
                'record_count': count
            }
        
        return coverage
    
    def delete_old_data(self, before_date: date) -> int:
        """
        Delete price data older than specified date
        
        Args:
            before_date: Delete records before this date
            
        Returns:
            Number of records deleted
        """
        deleted = self.db.query(PriceData).filter(
            PriceData.date < before_date
        ).delete()
        self.db.commit()
        return deleted
