from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    log_level: str = "INFO"

    database_url: str
    redis_url: str
    celery_broker_url: str
    celery_result_backend: str

    openrouter_api_key: str | None = None
    anthropic_api_key: str | None = None
    openai_api_key: str | None = None

    # Dimension of the embedding vectors stored in pgvector columns. Must match
    # the output size of whichever embedding model the AI processing layer uses
    # (1536 = OpenAI text-embedding-3-small). Changing this requires a migration.
    embedding_dimension: int = 1536


settings = Settings()
