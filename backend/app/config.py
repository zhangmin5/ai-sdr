from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///./salesforge.db"

    # LLM Configuration
    LLM_PROVIDER: str = "openai"  # openai / zhipu / deepseek
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_BASE_URL: Optional[str] = None

    # Legacy aliases (kept for backward compat)
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]

    # Application metadata
    APP_NAME: str = "SalesForge AI"
    APP_VERSION: str = "0.1.0"
    DEFAULT_LANGUAGE: str = "zh"

    # Auth / JWT
    SECRET_KEY: str = "dev-secret-change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # Follow-up delays (days) for steps 1-4+
    FOLLOWUP_DELAYS: list[int] = [1, 3, 7, 14]

    # SMTP Configuration
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASS: str = ""
    SMTP_FROM_NAME: str = "SalesForge AI"
    SMTP_FROM_EMAIL: str = ""
    SMTP_MOCK: bool = True  # Default to mock mode

    # Feishu (Lark) Configuration
    FEISHU_APP_ID: str = ""
    FEISHU_APP_SECRET: str = ""
    FEISHU_MOCK: bool = True
    FEISHU_BASE_URL: str = "https://open.feishu.cn/open-apis"

    # WeCom (企业微信) Configuration
    WECOM_CORP_ID: str = ""
    WECOM_CORP_SECRET: str = ""
    WECOM_AGENT_ID: str = ""
    WECOM_MOCK: bool = True

    # Email Warmup Configuration
    WARMUP_DAILY_LIMITS: str = '{"1":5,"3":10,"7":20,"14":50,"30":100}'
    WARMUP_ENABLED: bool = True
    BUSINESS_HOURS_START: int = 9
    BUSINESS_HOURS_END: int = 18

    # Scheduler Configuration
    SCHEDULER_ENABLED: bool = True
    SCHEDULER_PROCESS_INTERVAL: int = 60  # seconds between processing runs
    DAILY_REPORT_HOUR: int = 18  # 6pm – hour of day to generate daily report
    FOLLOWUP_CHECK_INTERVAL: int = 300  # 5 minutes between follow-up checks

    model_config = {"env_file": ".env"}

    @property
    def effective_api_key(self) -> str:
        """Return LLM_API_KEY if set, otherwise fall back to OPENAI_API_KEY."""
        return self.LLM_API_KEY or self.OPENAI_API_KEY

    @property
    def effective_model(self) -> str:
        """Return LLM_MODEL if explicitly set, otherwise fall back to OPENAI_MODEL."""
        if self.LLM_MODEL and self.LLM_MODEL != "gpt-4o-mini":
            return self.LLM_MODEL
        return self.OPENAI_MODEL or self.LLM_MODEL


settings = Settings()
