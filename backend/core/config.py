from typing import List, Optional, Dict, Any
from pydantic_settings import BaseSettings
from pydantic import field_validator, PostgresDsn
import os
from functools import lru_cache


class Settings(BaseSettings):
    # API Configuration
    PROJECT_NAME: str = "Salar de Atacama Water Monitor"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = False
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost",
        "http://localhost:3000",
        "http://localhost:8000",
        "https://aguaatacama.cl",
        "https://www.aguaatacama.cl"
    ]
    
    # Database
    POSTGRES_SERVER: str = os.getenv("POSTGRES_SERVER", "localhost")
    POSTGRES_PORT: int = int(os.getenv("POSTGRES_PORT", "5432"))
    POSTGRES_USER: str = os.getenv("POSTGRES_USER", "postgres")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "postgres")
    POSTGRES_DB: str = os.getenv("POSTGRES_DB", "salar_water_monitor")
    
    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
    
    @property
    def SYNC_DATABASE_URL(self) -> str:
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
    
    # Redis
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_PASSWORD: Optional[str] = os.getenv("REDIS_PASSWORD", None)
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    
    @property
    def REDIS_URL(self) -> str:
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
    
    # Celery
    CELERY_BROKER_URL: str = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
    CELERY_RESULT_BACKEND: str = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")
    
    # Satellite Data Sources
    COPERNICUS_USER: Optional[str] = os.getenv("COPERNICUS_USER")
    COPERNICUS_PASSWORD: Optional[str] = os.getenv("COPERNICUS_PASSWORD")
    PLANETARY_COMPUTER_KEY: Optional[str] = os.getenv("PLANETARY_COMPUTER_KEY")
    
    # Chilean Government APIs
    DGA_API_KEY: Optional[str] = os.getenv("DGA_API_KEY")
    SEIA_API_KEY: Optional[str] = os.getenv("SEIA_API_KEY")
    SQM_API_URL: str = "https://www.sqmsenlinea.com/api"
    
    # Storage
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")
    SATELLITE_DATA_DIR: str = os.getenv("SATELLITE_DATA_DIR", "./satellite_data")
    MAX_UPLOAD_SIZE: int = 100 * 1024 * 1024  # 100MB
    
    # Email Configuration
    SMTP_HOST: Optional[str] = os.getenv("SMTP_HOST")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: Optional[str] = os.getenv("SMTP_USER")
    SMTP_PASSWORD: Optional[str] = os.getenv("SMTP_PASSWORD")
    EMAILS_FROM_EMAIL: Optional[str] = os.getenv("EMAILS_FROM_EMAIL")
    EMAILS_FROM_NAME: str = "Salar Water Monitor"
    
    # SMS Configuration (Twilio)
    TWILIO_ACCOUNT_SID: Optional[str] = os.getenv("TWILIO_ACCOUNT_SID")
    TWILIO_AUTH_TOKEN: Optional[str] = os.getenv("TWILIO_AUTH_TOKEN")
    TWILIO_PHONE_NUMBER: Optional[str] = os.getenv("TWILIO_PHONE_NUMBER")
    
    # Monitoring Thresholds
    DEFAULT_WATER_LEVEL_MIN: float = 1.0  # meters
    DEFAULT_ARSENIC_MAX: float = 10.0  # ppb (WHO limit)
    DEFAULT_PH_MIN: float = 6.5
    DEFAULT_PH_MAX: float = 8.5
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_PERIOD: int = 60  # seconds
    
    # Subscription Tiers
    SUBSCRIPTION_TIERS: Dict[str, Dict[str, Any]] = {
        "community": {
            "name": "Community Free",
            "price": 0,
            "api_calls_per_month": 1000,
            "features": ["basic_monitoring", "alerts", "monthly_reports"],
            "data_retention_days": 90
        },
        "municipal": {
            "name": "Municipal/NGO",
            "price": 99,
            "api_calls_per_month": 10000,
            "features": ["advanced_analytics", "custom_reports", "api_access", "forecasting"],
            "data_retention_days": 365
        },
        "enterprise": {
            "name": "Enterprise Mining",
            "price": 15000,
            "api_calls_per_month": -1,  # Unlimited
            "features": ["compliance_monitoring", "real_time_streaming", "predictive_analytics", "custom_integration"],
            "data_retention_days": -1  # Unlimited
        }
    }
    
    # Localization
    SUPPORTED_LANGUAGES: List[str] = ["es", "en", "kun"]  # Spanish, English, Kunza
    DEFAULT_LANGUAGE: str = "es"
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = "json"
    
    # Feature Flags
    ENABLE_SATELLITE_PROCESSING: bool = True
    ENABLE_COMMUNITY_REPORTS: bool = True
    ENABLE_PREDICTIVE_MODELS: bool = False
    ENABLE_SMS_ALERTS: bool = True
    
    # Cache TTL (seconds)
    CACHE_TTL_LATEST_READING: int = 300  # 5 minutes
    CACHE_TTL_DAILY_STATS: int = 3600  # 1 hour
    CACHE_TTL_SATELLITE_IMAGE: int = 86400  # 24 hours
    
    # Map Configuration
    MAP_CENTER_LAT: float = -23.5
    MAP_CENTER_LON: float = -68.3
    MAP_DEFAULT_ZOOM: int = 10
    
    class Config:
        case_sensitive = True
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "allow"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


settings = get_settings()