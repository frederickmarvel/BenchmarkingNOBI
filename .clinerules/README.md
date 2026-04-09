# Benchmarking Engine - Cline Rules

This folder contains instructions and context for working on the Benchmarking Engine project.

## Project Overview

The **Benchmarking Engine** is a Buy & Hold cryptocurrency portfolio benchmarking system that tracks NAV (Net Asset Value) performance for BTC, ETH, and SOL investments in Indonesian Rupiah (IDR).

### Key Business Rules

1. **Portfolio Configuration**:
   - Initial Capital: 100,000,000 IDR (100 Million)
   - Starting NAV: 1000 IDR
   - Allocation: 50% BTC, 30% ETH, 20% SOL
   - Start Date: January 6, 2026

2. **NAV Formula**:
   ```
   NAV = Starting_NAV × (Current_Portfolio_Value / Initial_Portfolio_Value)
   
   Current_Portfolio_Value = (BTC_qty × BTC_price) + (ETH_qty × ETH_price) + (SOL_qty × SOL_price)
   ```

3. **Holdings Calculation** (on initialization):
   ```
   BTC_qty = 50,000,000 IDR / BTC_price
   ETH_qty = 30,000,000 IDR / ETH_price
   SOL_qty = 20,000,000 IDR / SOL_price
   ```

## Tech Stack

- **Framework**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL 15
- **ORM**: SQLAlchemy 2.0
- **Validation**: Pydantic 2.0
- **API Client**: Indodax Public API
- **Containerization**: Docker + Docker Compose

## Important Files

| File | Purpose |
|------|---------|
| `app/config.py` | Configuration - change portfolio settings here |
| `app/services/nav_engine.py` | NAV calculation logic - core business logic |
| `app/services/indodax.py` | Indodax API client |
| `app/routers/benchmark.py` | API endpoints |
| `app/models/database.py` | Database schema definitions |
| `scripts/init_db.py` | Database initialization script |

## Environment Variables

All configuration is managed via environment variables (see `.env.example`):

```bash
DATABASE_URL=postgresql://benchmark_user:benchmark_pass@localhost:5432/benchmark_db
INITIAL_CAPITAL=100000000
STARTING_NAV=1000.0
ALLOCATION_BTC=0.50
ALLOCATION_ETH=0.30
ALLOCATION_SOL=0.20
START_DATE=2026-01-06
HISTORY_DAYS=180
```

## Common Tasks

### 1. Adding a New Cryptocurrency
1. Update `app/config.py` - add new allocation setting
2. Update `app/models/database.py` - add to SUPPORTED_SYMBOLS
3. Update `app/models/schemas.py` - add Pydantic schema
4. Update `app/services/nav_engine.py` - update calculation logic
5. Update `app/services/indodax.py` - update API client if needed
6. Update `app/services/data_fetcher.py` - add to SUPPORTED_SYMBOLS
7. Update `app/routers/benchmark.py` - add new endpoints
8. Update `scripts/init_db.py` - update sample data generation

### 2. Modifying NAV Calculation
- Edit `app/services/nav_engine.py`
- The `NAVEngine` class contains all calculation methods
- Key methods: `calculate_nav()`, `calculate_portfolio_value()`, `calculate_nav_change_pct()`

### 3. Adding New API Endpoints
- Add route in `app/routers/benchmark.py`
- Follow existing patterns for consistency
- Add corresponding Pydantic schemas in `app/models/schemas.py`

### 4. Changing Portfolio Start Date
1. Update `START_DATE` in `.env` or environment variable
2. Re-run initialization: `python scripts/init_db.py`
3. This will create a new portfolio snapshot

## API Endpoints Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/benchmark/portfolio` | Full portfolio summary with NAV |
| GET | `/api/v1/benchmark/nav` | Current NAV value |
| GET | `/api/v1/benchmark/history` | 180-day NAV history |
| GET | `/api/v1/prices/{symbol}` | Price history for asset |
| POST | `/api/v1/prices/fetch` | Fetch prices from Indodax |
| POST | `/api/v1/benchmark/initialize` | Initialize portfolio |
| GET | `/api/v1/health` | Health check |
| GET | `/` | API information |
| GET | `/ping` | Simple ping |

## Database Tables

### price_data
Stores daily closing prices for cryptocurrencies.
- `symbol`: btc, eth, sol
- `date`: Date of the price
- `close_price`: Closing price in IDR

### portfolio_snapshots
Stores initial portfolio holdings at start date.
- `snapshot_date`: Portfolio start date
- `btc_quantity`, `eth_quantity`, `sol_quantity`: Initial holdings

### nav_history
Stores calculated NAV values.
- `date`: Date
- `nav_value`: Calculated NAV
- `nav_change_pct`: Change percentage from starting NAV

## Docker Commands

```bash
# Start services
docker-compose up -d

# Stop services
docker-compose down

# View logs
docker-compose logs -f

# Shell into app
docker-compose exec app bash

# Initialize database
docker-compose exec app python scripts/init_db.py
```

## Development Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run locally
uvicorn app.main:app --reload

# Run with Make
make run

# Initialize database
make db-init
```

## Testing

The project includes a `MockIndodaxClient` in `app/services/indodax.py` for testing without real API calls.

Use `use_mock=True` in the fetcher service to use mock data.

## Notes for Future Development

1. **Historical Data**: Currently uses mock data. For real historical data, integrate with CoinGecko or another historical price API.

2. **Scheduled Jobs**: Add APScheduler for daily price updates. The `app/services/data_fetcher.py` has methods ready for scheduled execution.

3. **Error Handling**: The Indodax API client includes error handling but no retry logic. Consider adding exponential backoff for production.

4. **CORS**: Currently allows all origins. Restrict in production.

5. **Authentication**: No authentication implemented. Add if exposing publicly.
