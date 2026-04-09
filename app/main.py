"""
Benchmarking Engine - FastAPI Application
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import init_db, engine
from app.routers import benchmark

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting Benchmarking Engine...")
    logger.info(f"Initial Capital: {settings.initial_capital:,} IDR")
    logger.info(f"Starting NAV: {settings.starting_nav}")
    logger.info(f"Allocation: BTC={settings.allocation_btc*100}%, ETH={settings.allocation_eth*100}%, SOL={settings.allocation_sol*100}%")
    logger.info(f"Start Date: {settings.start_date}")
    
    # Initialize database tables
    try:
        init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Benchmarking Engine...")


# Create FastAPI application
app = FastAPI(
    title="Benchmarking Engine",
    description="""
    ## Buy & Hold Benchmarking Engine
    
    This API provides portfolio benchmarking capabilities for cryptocurrency investments.
    
    ### Features
    - **Portfolio Simulation**: Buy & Hold strategy with BTC, ETH, SOL
    - **NAV Calculation**: Track Net Asset Value over time
    - **180-Day History**: Access rolling 180-day performance data
    - **Real-time Prices**: Live prices from Indodax exchange
    
    ### Portfolio Configuration
    - Initial Capital: 100,000,000 IDR
    - Starting NAV: 1000 IDR
    - Allocation: 50% BTC, 30% ETH, 20% SOL
    - Start Date: January 6, 2026
    """,
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(benchmark.router)


@app.get("/", tags=["root"])
def root():
    """Root endpoint - API information"""
    return {
        "name": "Benchmarking Engine",
        "version": "1.0.0",
        "description": "Buy & Hold cryptocurrency portfolio benchmarking API",
        "documentation": "/docs",
        "portfolio": {
            "initial_capital": settings.initial_capital,
            "starting_nav": settings.starting_nav,
            "allocation": {
                "btc": settings.allocation_btc * 100,
                "eth": settings.allocation_eth * 100,
                "sol": settings.allocation_sol * 100
            },
            "start_date": settings.start_date
        },
        "endpoints": {
            "portfolio": "/api/v1/benchmark/portfolio",
            "nav": "/api/v1/benchmark/nav",
            "history": "/api/v1/benchmark/history",
            "prices_btc": "/api/v1/prices/btc",
            "prices_eth": "/api/v1/prices/eth",
            "prices_sol": "/api/v1/prices/sol",
            "initialize": "/api/v1/benchmark/initialize",
            "fetch": "/api/v1/prices/fetch",
            "health": "/api/v1/health"
        }
    }


@app.get("/ping", tags=["health"])
def ping():
    """Simple ping endpoint"""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
