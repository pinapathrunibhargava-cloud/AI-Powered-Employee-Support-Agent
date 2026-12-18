from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


DEFAULT_KB_STORAGE_DIR = str(Path(__file__).resolve().parents[2] / 'data')
DEFAULT_CHROMA_PERSIST_DIR = str(
    Path(__file__).resolve().parents[2] / 'data' / 'chromadb'
)


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        extra='ignore',
    )

    app_env: str = Field(default='development', alias='APP_ENV')
    app_name: str = Field(
        default='AI-Powered Employee Support Agent API', alias='APP_NAME'
    )
    api_v1_prefix: str = Field(default='/api/v1', alias='API_V1_PREFIX')

    mysql_host: str = Field(default='localhost', alias='MYSQL_HOST')
    mysql_port: int = Field(default=3306, alias='MYSQL_PORT')
    mysql_database: str = Field(default='employee_support_db', alias='MYSQL_DATABASE')
    mysql_user: str = Field(default='support_user', alias='MYSQL_USER')
    mysql_password: str = Field(default='support_pass', alias='MYSQL_PASSWORD')
    database_url_override: str | None = Field(default=None, alias='DATABASE_URL')

    jwt_secret_key: str = Field(
        default='dev-only-insecure-secret-change-in-env', alias='JWT_SECRET_KEY'
    )
    jwt_algorithm: str = Field(default='HS256', alias='JWT_ALGORITHM')
    jwt_access_token_expire_minutes: int = Field(
        default=480, alias='JWT_ACCESS_TOKEN_EXPIRE_MINUTES'
    )

    cors_origins_raw: str = Field(
        default='http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000',
        alias='CORS_ORIGINS',
    )

    seed_demo_data: bool = Field(default=True, alias='SEED_DEMO_DATA')

    # Default entitlement structure (8 Annual + 5 Sick + 3 Casual = 16 days)
    default_annual_leave_days: int = 8
    default_sick_leave_days: int = 5
    default_casual_leave_days: int = 3

    # Knowledge Base & Document Processing (Phase 4A)
    kb_storage_dir: str = Field(
        default=DEFAULT_KB_STORAGE_DIR, alias='KB_STORAGE_DIR'
    )
    kb_max_file_size_mb: int = Field(default=15, alias='KB_MAX_FILE_SIZE_MB')
    kb_chunk_size: int = Field(default=1000, alias='KB_CHUNK_SIZE')
    kb_chunk_overlap: int = Field(default=150, alias='KB_CHUNK_OVERLAP')

    # Vector Database, Embeddings & Groq RAG (Phase 4B)
    embedding_model: str = Field(
        default='sentence-transformers/all-MiniLM-L6-v2', alias='EMBEDDING_MODEL'
    )
    embedding_device: str = Field(default='cpu', alias='EMBEDDING_DEVICE')
    chroma_persist_directory: str = Field(
        default=DEFAULT_CHROMA_PERSIST_DIR, alias='CHROMA_PERSIST_DIRECTORY'
    )
    chroma_collection_name: str = Field(
        default='employee_support_knowledge', alias='CHROMA_COLLECTION_NAME'
    )
    groq_api_key: str | None = Field(default=None, alias='GROQ_API_KEY')
    groq_model: str = Field(default='openai/gpt-oss-120b', alias='GROQ_MODEL')
    groq_temperature: float = Field(default=0.2, alias='GROQ_TEMPERATURE')
    groq_timeout_seconds: float = Field(default=30.0, alias='GROQ_TIMEOUT_SECONDS')
    rag_top_k: int = Field(default=5, alias='RAG_TOP_K')
    rag_relevance_threshold: float = Field(
        default=0.35, alias='RAG_RELEVANCE_THRESHOLD'
    )

    # AI Agent & Controlled Confirmation (Phase 5B)
    agent_action_signing_secret: str = Field(
        default='dev-only-agent-action-hmac-secret-change-in-env',
        alias='AGENT_ACTION_SIGNING_SECRET',
    )
    agent_confirmation_ttl_minutes: int = Field(
        default=15, alias='AGENT_CONFIRMATION_TTL_MINUTES'
    )
    agent_max_tool_iterations: int = Field(
        default=3, alias='AGENT_MAX_TOOL_ITERATIONS'
    )

    @property
    def database_url(self) -> str:
        if self.database_url_override:
            return self.database_url_override
        encoded_user = quote_plus(self.mysql_user)
        encoded_password = quote_plus(self.mysql_password)
        return (
            f'mysql+pymysql://{encoded_user}:{encoded_password}'
            f'@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}'
        )

    @property
    def cors_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins_raw.split(',')
            if origin.strip()
        ]


    @property
    def kb_max_file_size_bytes(self) -> int:
        return self.kb_max_file_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
