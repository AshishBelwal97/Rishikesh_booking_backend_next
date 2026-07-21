from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Rishikesh Scooty Rental API"
    api_v1_prefix: str = "/api/v1"
    environment: str = "development"

    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db_name: str = "rishikesh_booking"

    jwt_secret_key: str = "change-me-in-.env"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30

    cors_origins: list[str] = ["http://localhost:3000"]

    advance_payment_percentage: float = 0.2
    late_fee_per_hour: float = 100.0
    upload_dir: str = "uploads"
    max_upload_size_mb: int = 5
    backend_base_url: str = "http://localhost:8000"

    # WhatsApp notifications via Twilio (Sandbox or a real WhatsApp Business
    # number). Left empty by default — notifications are skipped silently
    # until all three are set, everything else keeps working normally.
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_from: str = ""  # e.g. "whatsapp:+14155238886"
    admin_whatsapp_number: str = ""  # e.g. "whatsapp:+919999999999"


settings = Settings()
