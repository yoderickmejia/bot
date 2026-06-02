import os
import sys
import types
import uuid
import warnings
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

# ---------------------------------------------------------------------------
# 1. Suprimir DeprecationWarning de passlib/crypt ANTES de que se importe.
#    passlib 1.7.4 usa el módulo `crypt` de stdlib que fue deprecado en
#    Python 3.12 y eliminado en 3.13. La advertencia se emite en el import,
#    por lo que hay que filtrarla antes de cualquier `import passlib.*`.
# ---------------------------------------------------------------------------
warnings.filterwarnings(
    "ignore",
    message="'crypt' is deprecated",
    category=DeprecationWarning,
    module="passlib",
)

# ---------------------------------------------------------------------------
# 2. Mock de pyodbc ANTES de importar cualquier módulo de la app.
#    app/db/sqlserver.py hace `import pyodbc` en el top-level; si pyodbc no
#    está instalado (solo disponible dentro del contenedor con ODBC driver)
#    la colección de tests falla. Insertar un módulo falso en sys.modules
#    evita el error sin necesidad de instalar pyodbc.
# ---------------------------------------------------------------------------
if "pyodbc" not in sys.modules:
    _pyodbc_mock = types.ModuleType("pyodbc")
    _pyodbc_mock.connect = MagicMock()  # type: ignore[attr-defined]
    _pyodbc_mock.Connection = MagicMock()  # type: ignore[attr-defined]
    sys.modules["pyodbc"] = _pyodbc_mock

# ---------------------------------------------------------------------------
# 3. Variables de entorno para Settings (pydantic-settings con lru_cache).
#    Deben estar antes de cualquier `from app.config import settings`.
# ---------------------------------------------------------------------------
os.environ.setdefault("POSTGRES_URL", "postgresql+asyncpg://test:test@localhost:5432/test")
os.environ.setdefault("SQLSERVER_HOST", "localhost")
os.environ.setdefault("SQLSERVER_USERNAME", "test")
os.environ.setdefault("SQLSERVER_PASSWORD", "test")
os.environ.setdefault("OLLAMA_URL", "http://localhost:11434")
os.environ.setdefault("TWILIO_ACCOUNT_SID", "AC" + "0" * 32)
os.environ.setdefault("TWILIO_AUTH_TOKEN", "test_twilio_auth_token")
os.environ.setdefault("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-unit-tests-only-not-production")

from app.models.sesion import Sesion  # noqa: E402
from app.schemas.empleado import Empleado  # noqa: E402


@pytest.fixture
def mock_db() -> AsyncMock:
    """Mock de AsyncSession de PostgreSQL para tests unitarios.

    `execute()` retorna un resultado con `scalar_one_or_none() = None` por
    defecto — los tests que necesiten otro comportamiento pueden hacer
    `mock_db.execute = AsyncMock(return_value=...)` para sobrescribirlo.
    """
    session = AsyncMock()
    session.flush = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.add = MagicMock()
    session.delete = AsyncMock()

    default_result = MagicMock()
    default_result.scalar_one_or_none.return_value = None
    default_result.scalar_one.return_value = 0
    default_result.scalars.return_value.all.return_value = []
    default_result.all.return_value = []
    session.execute = AsyncMock(return_value=default_result)

    nested_cm = AsyncMock()
    nested_cm.__aenter__ = AsyncMock(return_value=nested_cm)
    nested_cm.__aexit__ = AsyncMock(return_value=None)
    session.begin_nested = MagicMock(return_value=nested_cm)

    return session


@pytest.fixture
def empleado_ejemplo() -> Empleado:
    """Empleado de ejemplo para tests."""
    return Empleado(
        cedula="12345678",
        numero_empleado="EMP001",
        nombre="Juan",
        apellido="Pérez",
        cargo="Analista",
        departamento="IT",
    )


def _sesion_base(paso: str, paso_temporal: dict | None = None) -> Sesion:
    ahora = datetime.now(timezone.utc)
    s = Sesion()
    s.id = uuid.uuid4()
    s.telefono_whatsapp = "+58412345678"
    s.cedula = None
    s.paso = paso
    s.paso_temporal = paso_temporal or {}
    s.autenticado = False
    s.creada_en = ahora
    s.expira_en = ahora + timedelta(minutes=20)
    s.ultimo_mensaje = ahora
    return s


@pytest.fixture
def sesion_saludo() -> Sesion:
    """Sesión recién creada, en paso inicial 'saludo'."""
    return _sesion_base("saludo")


@pytest.fixture
def sesion_esperando_cedula() -> Sesion:
    """Sesión en paso 'esperando_cedula'."""
    return _sesion_base("esperando_cedula")


@pytest.fixture
def sesion_esperando_numero() -> Sesion:
    """Sesión en paso 'esperando_numero' con cédula ya capturada en paso_temporal."""
    return _sesion_base("esperando_numero", {"cedula": "12345678"})


@pytest.fixture
def sesion_autenticada() -> Sesion:
    """Sesión completamente autenticada."""
    s = _sesion_base("autenticado")
    s.cedula = "12345678"
    s.autenticado = True
    return s
