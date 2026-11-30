from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://harari:harari@localhost:5432/harari"

    anthropic_api_key: str = ""
    llm_model: str = "claude-sonnet-5-5"

    # LaBSE is multilingual (incl. Amharic, Ge'ez script) and outputs 768-dim vectors.
    # If you change models, update vector(768) in db/schema.sql too.
    embedding_model: str = "sentence-transformers/LaBSE"
    retrieval_k: int = 8

    admin_token: str = "change-me"
    cors_origins: list[str] = ["http://localhost:5173"]


settings = Settings()
