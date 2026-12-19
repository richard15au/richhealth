from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/richhealth"
    ai_provider: str = "gemini"  # "gemini" | "openai_compat"
    use_vertex_ai: bool = False
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "gemini-embedding-001"
    gcp_project_id: str = ""
    gcp_location: str = "us-central1"
    # External OpenAI-compatible provider (e.g. OmniRoute, DeepSeek, OpenRouter)
    openai_base_url: str = ""
    openai_api_key: str = ""
    openai_model: str = ""
    openai_embedding_model: str = ""
    embedding_dim: int = 768
    cors_origins: str = "http://localhost:3000"


settings = Settings()
