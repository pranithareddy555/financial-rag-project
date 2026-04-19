from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    collection_name: str = "financial_rag"
    chroma_dir: str = "data/chroma"
    chunk_size: int = 1200
    chunk_overlap: int = 200
    use_ollama: bool = False
    ollama_model: str = "gemma:2b"
    top_k_default: int = 4

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)


settings = Settings()
