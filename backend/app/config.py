from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración central de la aplicación leída desde variables de entorno o .env."""

    # PostgreSQL
    postgres_url: str  # postgresql+asyncpg://user:pass@host:port/db

    # SQL Server (externo, solo lectura)
    sqlserver_host: str
    sqlserver_port: int = 1433
    sqlserver_database: str = "qa_eikon_k8s"
    sqlserver_username: str
    sqlserver_password: str

    # Ollama (Kubernetes ClusterIP)
    ollama_url: str  # ej: http://ollama-service:11434
    ollama_model: str = "mistral"
    ollama_timeout: int = 30

    # WhatsApp vía Twilio
    twilio_account_sid: str  # empieza con AC...
    twilio_auth_token: str  # usado también para validar X-Twilio-Signature
    twilio_whatsapp_from: str  # ej: whatsapp:+14155238886 (sandbox)
    # URL pública base del webhook (ej: https://abc.ngrok-free.app). Si está
    # seteada, se usa para reconstruir la URL exacta al validar la firma de
    # Twilio (necesario detrás de ngrok/ingress donde el host interno difiere).
    twilio_webhook_base_url: str = ""

    # JWT
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480  # 8 horas (alineado con cookie max-age)

    # Cookie de autenticación (httpOnly, frontend nunca ve el token)
    cookie_name: str = "dwn_auth"
    cookie_secure: bool = False  # True en producción (HTTPS), False en dev

    # CORS: lista separada por comas
    frontend_origin: str = "http://localhost:3000"

    # Registro: dominios de email corporativos permitidos (lista separada por comas).
    # Solo correos de estos dominios pueden crear una cuenta en el portal.
    registro_dominios_permitidos: str = "dwn.com.do,a24.com.do"

    # Nombre del asistente virtual de WhatsApp. Parametrizable porque el nombre
    # final está pendiente de aprobación (hoy "Watchi").
    asistente_nombre: str = "Watchi"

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

    @property
    def registro_dominios_list(self) -> list[str]:
        """Parsea REGISTRO_DOMINIOS_PERMITIDOS como lista de dominios en minúsculas."""
        return [
            d.strip().lower()
            for d in self.registro_dominios_permitidos.split(",")
            if d.strip()
        ]

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)


@lru_cache
def get_settings() -> Settings:
    """Retorna la instancia de Settings cacheada (singleton)."""
    return Settings()


settings: Settings = get_settings()
