"""
Configuration management for Benchmarking Engine
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Database
    database_url: str = "postgresql://benchmark_user:benchmark_pass@localhost:5432/benchmark_db"
    
    # Application
    app_name: str = "Benchmarking Engine"
    debug: bool = False
    
    # Portfolio Configuration
    initial_capital: float = 100_000_000  # 100 million IDR
    starting_nav: float = 1000.0  # Starting NAV value
    allocation_btc: float = 0.50  # 50%
    allocation_eth: float = 0.30  # 30%
    allocation_sol: float = 0.20  # 20%
    
    # Date Configuration
    start_date: str = "2026-01-06"  # Portfolio start date
    
    # Historical Data
    history_days: int = 180  # Days of historical data to show
    
    # Indodax API
    indodax_base_url: str = "https://indodax.com/api"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
