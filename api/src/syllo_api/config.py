from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    turso_database_url: str
    turso_auth_token: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )

settings = Settings()