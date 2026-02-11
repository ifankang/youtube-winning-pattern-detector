from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    DATABASE_URL: str
    AGENTBAY_API_KEY: str
    OPENAI_API_KEY: str
    OPENAI_BASE_URL: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o"
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
