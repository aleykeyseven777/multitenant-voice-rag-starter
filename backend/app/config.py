from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = ROOT_DIR / ".env"

# Pydantic liest die .env nur in die Settings-Felder. Das Gateway (gemini_service / elevenlabs_service)
# prueft aber os.getenv("USE_SPECULATIVE_GATEWAY") -> ohne diese Zeilen lief es im Backend nie.
try:
    import os as _os
    from dotenv import dotenv_values as _dotenv_values

    for _k in ("USE_SPECULATIVE_GATEWAY", "VOICE_LLM_MODEL"):
        _v = _dotenv_values(ENV_FILE).get(_k)
        if _v is not None and _k not in _os.environ:
            _os.environ[_k] = _v
except Exception:  # dotenv optional; dann gilt nur der echte Prozess-Env
    pass


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ENV_FILE), extra="ignore")

    use_local_json: bool = True  # env: USE_LOCAL_JSON=true
    database_url: str = "postgresql+asyncpg://callmenu:callmenu_dev_local@localhost:5432/callmenu"
    redis_url: str = ""
    jwt_secret: str = "dev-secret-change-in-production"
    jwt_expire_minutes: int = 1440
    xai_api_key: str = ""
    gemini_api_key: str = ""
    openai_api_key: str = ""
    elevenlabs_api_key: str = ""
    firecrawl_api_key: str = ""
    default_llm_provider: str = "gemini"
    default_llm_model: str = "gemini-3.5-flash"
    embedding_model: str = "text-embedding-3-small"
    cors_origins: str = "http://localhost:3000"
    app_url: str = "http://localhost:3000"
    xai_voice_model: str = "grok-voice-latest"

    # Telephony & Maps
    google_maps_api_key: str = ""
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""  # From for outbound; prefer owned number
    twilio_inbound_number: str = ""  # e.g. +1507… US test line
    telnyx_api_key: str = ""
    telnyx_connection_id: str = ""
    telnyx_phone_number: str = ""
    telnyx_verified_number: str = ""
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""

    @field_validator("use_local_json", mode="before")
    @classmethod
    def parse_bool(cls, v):
        if isinstance(v, str):
            return v.strip().lower() in ("true", "1", "yes")
        return bool(v)

    @field_validator(
        "xai_api_key",
        "gemini_api_key",
        "openai_api_key",
        "elevenlabs_api_key",
        "firecrawl_api_key",
        "twilio_auth_token",
        "twilio_account_sid",
        "twilio_phone_number",
        "twilio_inbound_number",
        "telnyx_api_key",
        "telnyx_connection_id",
        "telnyx_phone_number",
        "telnyx_verified_number",
        "stripe_secret_key",
        "stripe_webhook_secret",
        mode="before",
    )
    @classmethod
    def strip_secret(cls, v):
        return v.strip() if isinstance(v, str) else v


settings = Settings()