from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    DATABASE_URL: str = "postgresql+psycopg2://vertexspace_user:vertexspace_pass@localhost:5432/vertexspace_db"
    SECRET_KEY: str = "dev-secret-do-not-use-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    APP_ENV: str = "development"

    # Timezone constants (not configurable — business requirement)
    IST_TZ: str = "Asia/Kolkata"
    UTC_TZ: str = "UTC"

    # Booking grid in minutes
    SLOT_GRID_MINUTES: int = 15
    BOOKING_BUFFER_MINUTES: int = 15

    # Business hours in IST
    BUSINESS_START_HOUR: int = 8
    BUSINESS_END_HOUR: int = 20

    # Waitlist offer validity
    WAITLIST_OFFER_VALID_MINUTES: int = 10


settings = Settings()
