import os
from typing import List, Optional, Union
from pydantic_settings import BaseSettings
from pydantic import validator


class Settings(BaseSettings):
    # Telegram Bot settings
    TELEGRAM_BOT_TOKEN: str
    DAILY_SCENARIO_LIMIT: int = 5
    ADMIN_CHAT_IDS: Optional[str] = None
    
    # Database settings
    DB_HOST: str
    DB_PORT: int = 5432
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str
    
    # Application settings
    TZ: str = "UTC"
    LOG_LEVEL: str = "INFO"
    
    # Webhook settings (optional)
    WEBHOOK_HOST: Optional[str] = None
    WEBHOOK_PATH: Optional[str] = None
    WEBHOOK_PORT: Optional[int] = None
    
    @property
    def admin_chat_ids_list(self) -> List[int]:
        """Parse ADMIN_CHAT_IDS into a list of integers."""
        if not self.ADMIN_CHAT_IDS:
            return []
        
        try:
            # If it's a comma-separated string
            if isinstance(self.ADMIN_CHAT_IDS, str):
                return [int(x.strip()) for x in self.ADMIN_CHAT_IDS.split(",") if x.strip().isdigit()]
            # If it's already a list
            elif isinstance(self.ADMIN_CHAT_IDS, list):
                return [int(x) for x in self.ADMIN_CHAT_IDS if str(x).strip().isdigit()]
            # If it's a single integer
            elif isinstance(self.ADMIN_CHAT_IDS, int):
                return [self.ADMIN_CHAT_IDS]
        except Exception as e:
            print(f"Error parsing ADMIN_CHAT_IDS: {e}")
            return []
        
        return []
    
    @property
    def database_url(self) -> str:
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        # Allow extra fields to be present in the environment without causing validation errors
        extra = "ignore"


settings = Settings()
print(f"Parsed ADMIN_CHAT_IDS: {settings.admin_chat_ids_list}")