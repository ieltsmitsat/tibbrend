"""Application settings loaded from environment variables (.env)."""

from typing import Any

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    PROJECT_NAME: str = "Kitob Do'koni AI Bot"
    ENVIRONMENT: str = "development"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Telegram
    BOT_TOKEN: str = Field(default="")
    COURIER_BOT_TOKEN: str = ""  # separate bot for couriers; empty = disabled
    ADMIN_GROUP_ID: int | None = None  # group/chat where new orders and receipts are posted
    ADMIN_TELEGRAM_IDS: str = ""  # comma separated; these users can run admin commands in the bot
    # Public HTTPS address of the Mini App, e.g. https://shop.example.com/app/ (empty = Mini App button hidden)
    WEBAPP_URL: str = ""
    WEBAPP_INIT_DATA_TTL: int = 86400  # seconds a Telegram initData signature stays valid

    # TolovAPI (tolovapi.uz, @AvtoTolovApp): automatic HUMO/UZCARD payment confirmation. Empty = manual receipts.
    TOLOVAPI_SHOP_ID: int | None = None
    TOLOVAPI_KEY: str = ""
    TOLOVAPI_URL: str = "https://tolovapi.uz/api"
    TOLOVAPI_POLL_SECONDS: float = 3.0

    @property
    def tolovapi_enabled(self) -> bool:
        return bool(self.TOLOVAPI_SHOP_ID and self.TOLOVAPI_KEY)

    @field_validator("ADMIN_GROUP_ID", "TOLOVAPI_SHOP_ID", mode="before")
    @classmethod
    def _empty_group_is_none(cls, v: Any) -> Any:
        # .env.example ships "ADMIN_GROUP_ID=" empty; treat that as "not configured" instead of crashing
        return None if isinstance(v, str) and not v.strip() else v

    # Admin web panel
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin123"
    ADMIN_SESSION_SECRET: str = "change-me-in-production"
    ADMIN_TOKEN_EXPIRE_DAYS: int = 7

    # Database / Redis
    DATABASE_URL: str = "sqlite+aiosqlite:///./kitob.db"
    REDIS_URL: str = ""  # optional; in-memory state is used when empty

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def _normalize_db_url(cls, v: Any) -> Any:
        if isinstance(v, str):
            if v.startswith("postgres://"):
                return v.replace("postgres://", "postgresql+asyncpg://", 1)
            if v.startswith("postgresql://"):
                return v.replace("postgresql://", "postgresql+asyncpg://", 1)
        return v

    # AI (Gemini primary, OpenAI optional fallback)
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_FALLBACK_MODEL: str = "gemini-3.1-flash-lite"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    AI_HISTORY_MESSAGES: int = 12
    DEBOUNCE_SECONDS: float = 3.0  # merge consecutive short messages into one question
    HUMAN_TAKEOVER_SECONDS: int = 1800  # AI pauses after an operator replies manually

    # Instagram (Meta Graph API)
    INSTAGRAM_ACCESS_TOKEN: str = ""
    INSTAGRAM_APP_SECRET: str = ""
    INSTAGRAM_VERIFY_TOKEN: str = "kitob_verify_token"
    INSTAGRAM_ACCOUNT_ID: str = ""  # optional; /me is used when empty
    INSTAGRAM_GRAPH_API_VERSION: str = "v21.0"

    @property
    def admin_ids(self) -> set[int]:
        return {int(x) for x in self.ADMIN_TELEGRAM_IDS.replace(" ", "").split(",") if x.strip().lstrip("-").isdigit()}

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"


settings = Settings()
