"""
Database Initialization Script

This script initializes the database with:
1. Database tables
2. Portfolio snapshot (if not exists)
3. Sample price data for testing
"""
import sys
import os
from datetime import date, timedelta

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, init_db
from app.services.data_fetcher import DataFetcherService
from app.services.indodax import MockIndodaxClient
from app.repositories.price_repo import PriceRepository
from app.config import get_settings

settings = get_settings()


def create_sample_prices(db):
    """Create sample price data for testing"""
    from app.models.database import PriceData
    
    repo = PriceRepository(db)
    
    # Generate sample data for the past 180 days
    today = date.today()
    start_date = today - timedelta(days=180)
    
    mock = MockIndodaxClient()
    
    print(f"Creating sample price data from {start_date} to {today}...")
    
    current_date = start_date
    while current_date <= today:
        # Get mock prices with slight daily variation
        prices = mock.get_prices(['btc', 'eth', 'sol'])
        
        for symbol, price in prices.items():
            # Add small daily variation for realism
            import random
            daily_variation = 1 + random.uniform(-0.02, 0.02)
            varied_price = price * daily_variation
            
            price_record = PriceData(
                symbol=symbol,
                date=current_date,
                close_price=varied_price,
                high_price=varied_price * 1.01,
                low_price=varied_price * 0.99,
                volume=random.uniform(100, 1000)
            )
            
            try:
                repo.upsert_price(price_record)
            except Exception as e:
                print(f"Error inserting price for {symbol} on {current_date}: {e}")
        
        current_date += timedelta(days=1)
    
    print(f"Sample price data created successfully!")


def initialize_portfolio(db):
    """Initialize portfolio with holdings"""
    fetcher = DataFetcherService(db, use_mock=True)
    
    print("Initializing portfolio...")
    
    try:
        result = fetcher.initialize_portfolio(
            snapshot_date=settings.start_date,
            use_mock_prices=True
        )
        
        print(f"Portfolio initialized successfully!")
        print(f"  Date: {result['snapshot'].snapshot_date}")
        print(f"  BTC Holdings: {result['holdings']['btc']:.8f}")
        print(f"  ETH Holdings: {result['holdings']['eth']:.8f}")
        print(f"  SOL Holdings: {result['holdings']['sol']:.8f}")
        print(f"  Total Value: {result['snapshot'].total_value_idr:,.0f} IDR")
        
        return True
    except Exception as e:
        print(f"Error initializing portfolio: {e}")
        return False


def main():
    """Main initialization function"""
    print("=" * 60)
    print("Benchmarking Engine - Database Initialization")
    print("=" * 60)
    print()
    
    # Initialize database tables
    print("1. Creating database tables...")
    try:
        init_db()
        print("   ✓ Tables created successfully")
    except Exception as e:
        print(f"   ✗ Error creating tables: {e}")
        return
    
    # Create database session
    db = SessionLocal()
    
    try:
        # Check if data already exists
        repo = PriceRepository(db)
        coverage = repo.get_data_coverage()
        
        has_data = any(c['record_count'] > 0 for c in coverage.values())
        
        if not has_data:
            print()
            print("2. Creating sample price data...")
            create_sample_prices(db)
        else:
            print()
            print("2. Sample data already exists, skipping...")
        
        # Initialize portfolio
        print()
        print("3. Initializing portfolio...")
        
        snapshot = repo.get_portfolio_snapshot(settings.start_date)
        if not snapshot:
            initialize_portfolio(db)
        else:
            print("   ✓ Portfolio already initialized")
        
        # Show summary
        print()
        print("=" * 60)
        print("Initialization Complete!")
        print("=" * 60)
        print()
        print("Data Coverage:")
        for symbol, info in repo.get_data_coverage().items():
            print(f"  {symbol.upper()}: {info['record_count']} records " +
                  f"({info['oldest_date']} to {info['newest_date']})")
        print()
        print("Portfolio Snapshot:")
        snapshot = repo.get_portfolio_snapshot(settings.start_date)
        if snapshot:
            print(f"  Date: {snapshot.snapshot_date}")
            print(f"  BTC: {snapshot.btc_quantity:.8f}")
            print(f"  ETH: {snapshot.eth_quantity:.8f}")
            print(f"  SOL: {snapshot.sol_quantity:.8f}")
        print()
        print("You can now start the API server with:")
        print("  docker-compose up -d")
        print("  or")
        print("  uvicorn app.main:app --reload")
        
    finally:
        db.close()


if __name__ == "__main__":
    main()
