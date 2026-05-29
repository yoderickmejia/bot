from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración central de la aplicación leída desde variables de entorno o .env."""

    # PostgreSQL
    postgres_url: str  # postgresql+asyncpg://user:pass@host:port/db

    # SQL Server (externo, solo lectura)
    sqlserver_host: str
    sqlserver_port: int = 1433
    sqlserver_database: str = "qa_eikon_lab"
    sqlserver_username: str
    sqlserver_password: str

    # Ollama (Kubernetes ClusterIP)
    ollama_url: str  # ej: http://ollama-service:11434
    ollama_model: str = "mistral"
    ollama_timeout: int = 30

    # WhatsApp Meta Cloud API
    whatsapp_phone_number_id: str
    whatsapp_access_token: str
    whatsapp_verify_token: str

    # JWT
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480  # 8 horas (alineado con cookie max-age)

    # Cookie de autenticación (httpOnly, frontend nunca ve el token)
    cookie_name: str = "dwn_auth"
    cookie_secure: bool = False  # True en producción (HTTPS), False en dev

    # CORS: lista separada por comas
    frontend_origin: str = "http://localhost:3000"

    # App
    app_env: str = "development"
    log_level: str = "INFO"

    @property
    def sqlserver_connection_string(self) -> str:
        """Genera el connection string ODBC para SQL Server."""
        return (
            f"DRIVER={{ODBC Driver 18 for SQL Server}};"
            f"SERVER={self.sqlserver_host},{self.sqlserver_port};"
            f"DATABASE={self.sqlserver_database};"
            f"UID={self.sqlserver_username};"
            f"PWD={self.sqlserver_password};"
            "TrustServerCertificate=yes;"
            "Encrypt=yes;"
        )

    @property
    def frontend_origins_list(self) -> list[str]:
        """Parsea FRONTEND_ORIGIN como lista (separado por comas)."""
        return [o.strip() for o in self.frontend_origin.split(",") if o.strip()]

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)


@lru_cache
def get_settings() -> Settings:
    """Retorna la instancia de Settings cacheada (singleton)."""
    return Settings()


settings: Settings = get_settings()
