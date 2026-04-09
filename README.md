# Benchmarking Engine

Buy & Hold cryptocurrency portfolio benchmarking engine for tracking NAV performance.

## Features

- **Portfolio Simulation**: Buy & Hold strategy with BTC, ETH, SOL
- **NAV Calculation**: Track Net Asset Value over time
- **180-Day History**: Access rolling 180-day performance data
- **Real-time Prices**: Live prices from Indodax exchange
- **Docker Ready**: Full PostgreSQL + App containerization

## Portfolio Configuration

- **Initial Capital**: 100,000,000 IDR
- **Starting NAV**: 1000 IDR
- **Allocation**: 50% BTC, 30% ETH, 20% SOL
- **Start Date**: January 6, 2026

## Quick Start

### Using Docker (Recommended)

```bash
# 1. Copy environment file
cp .env.example .env

# 2. Start services
docker-compose up -d

# 3. Initialize database with sample data
docker-compose exec app python scripts/init_db.py

# 4. Access API
open http://localhost:8000/docs
```

### Local Development

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set up PostgreSQL and create .env
cp .env.example .env
# Edit .env with your database credentials

# 3. Initialize database
python scripts/init_db.py

# 4. Run the application
uvicorn app.main:app --reload
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/benchmark/portfolio` | Get complete portfolio summary |
| GET | `/api/v1/benchmark/nav` | Get current NAV value |
| GET | `/api/v1/benchmark/history` | Get 180-day NAV history |
| GET | `/api/v1/prices/{symbol}` | Get price history for asset |
| POST | `/api/v1/prices/fetch` | Manually fetch prices |
| POST | `/api/v1/benchmark/initialize` | Initialize portfolio |
| GET | `/api/v1/health` | Health check |

## Example API Response

### Portfolio Summary
```json
{
  "portfolio_id": "buy_hold_btc_eth_sol",
  "start_date": "2026-01-06",
  "current_nav": 1250.50,
  "nav_change_pct": 25.05,
  "total_value_idr": 125050000,
  "holdings": {
    "btc_quantity": 0.0333,
    "eth_quantity": 0.667,
    "sol_quantity": 57.14
  }
}
```

## NAV Calculation

```
NAV = Starting_NAV × (Current_Portfolio_Value / Initial_Portfolio_Value)

Current_Portfolio_Value = (BTC_qty × BTC_price) + (ETH_qty × ETH_price) + (SOL_qty × SOL_price)
```

## Development

### Project Structure
```
benchmarking/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration
│   ├── database.py          # Database connection
│   ├── models/              # SQLAlchemy & Pydantic models
│   ├── services/            # Business logic
│   ├── repositories/        # Data access layer
│   └── routers/             # API routes
├── scripts/
│   └── init_db.py           # Database initialization
├── docker-compose.yaml      # Docker services
├── Dockerfile               # Application image
└── requirements.txt         # Python dependencies
```

### Make Commands
```bash
make install    # Install dependencies
make db-init    # Initialize database
make run        # Run application
make docker-up  # Start Docker services
make docker-down # Stop Docker services
make test       # Run tests
```

## License

MIT License
