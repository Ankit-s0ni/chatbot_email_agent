import os
from pydantic_settings import BaseSettings
from typing import Optional

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

class Settings(BaseSettings):
    # AI Provider Configuration
    ai_provider: str = "gemini"  # Options: "openai", "gemini", "anthropic"
    openai_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    
    # Model Configuration
    model_name: Optional[str] = None  # Auto-selected based on provider if not specified
    temperature: float = 0.7
    
    # Email Configuration
    sendgrid_api_key: Optional[str] = None
    from_email: Optional[str] = None
    from_name: Optional[str] = None
    
    # SMTP Configuration
    smtp_server: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_username: Optional[str] = None
    smtp_password: Optional[str] = None
    
    # Application Configuration
    conversation_threshold: int = 4  # Ask for email after 4 exchanges
    max_conversation_length: int = 10
    vector_db_path: str = "../data/vectordb"
    
    # Web Server Configuration
    host: str = "localhost"
    port: int = 8000
    debug: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# Global settings instance
settings = Settings()
