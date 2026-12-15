from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://harari:harari@localhost:5432/harari"

    anthropic_api_key: str = ""
    llm_model: str = "claude-sonnet-5-5"

    # LaBSE is multilingual (incl. Amharic, Ge'ez script) and outputs 768-dim vectors.
    # If you change models, update vector(768) in db/schema.sql too.
    embedding_model: str = "sentence-transformers/LaBSE"
    # Online (small server) set EMBEDDINGS_ENABLED=false: similar sentences are then found by
    # spelling similarity instead, and no 2 GB model needs to be loaded.
    embeddings_enabled: bool = True
    retrieval_k: int = 8

    # Speech-to-text for Harari. No model supports Harari yet, so this uses Meta's MMS model
    # with its Amharic adapter (closest available). First use downloads ~4 GB.
    # MMS is licensed CC-BY-NC 4.0 (non-commercial use only).
    asr_enabled: bool = True
    asr_model: str = "facebook/mms-1b-all"
    asr_lang: str = "amh"

    # Where voice recordings are saved (keep this folder out of Git).
    recordings_dir: str = "data/recordings"

    admin_token: str = "change-me"
    cors_origins: list[str] = ["http://localhost:5173"]


settings = Settings()
