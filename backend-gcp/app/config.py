"""
Configuration settings for AMRO Pilot Backend
"""
from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    # App
    APP_NAME: str = "AMRO Pilot API"
    DEBUG: bool = False
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8080
    
    # Database
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "amropilot"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = ""
    DB_SSL: bool = False
    
    # JWT
    JWT_SECRET: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRES_HOURS: int = 168  # 7 days
    
    # CORS
    CORS_ORIGINS: str = "https://test.amropilot.com,http://localhost:5173,http://localhost:3000"
    
    # External APIs
    GEMINI_API_KEY: str = ""
    JINA_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    BFL_API_KEY: str = ""
    
    # Stripe
    STRIPE_SECRET_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""
    
    @property
    def DATABASE_URL(self) -> str:
        ssl_param = "?ssl=require" if self.DB_SSL else ""
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}{ssl_param}"
    
    @property
    def DATABASE_URL_SYNC(self) -> str:
        """Synchronous database URL for migrations"""
        ssl_param = "?sslmode=require" if self.DB_SSL else ""
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}{ssl_param}"
    
    @property
    def CORS_ORIGINS_LIST(self) -> list:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

