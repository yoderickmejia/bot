import re
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator

from app.config import settings

# Política de contraseña: mínimo 10 caracteres, con al menos una minúscula,
# una mayúscula y un dígito. Se valida en servidor (nunca confiar solo en cliente).
_PASSWORD_MIN_LEN = 10
_RE_MINUSCULA = re.compile(r"[a-z]")
_RE_MAYUSCULA = re.compile(r"[A-Z]")
_RE_DIGITO = re.compile(r"\d")


class LoginRequest(BaseModel):
    """Credenciales de login para el portal admin."""

    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    """Datos de registro de un nuevo administrador del portal.

    Toda la validación es server-side: el dominio del email debe estar en la
    lista de dominios corporativos permitidos y la contraseña debe cumplir la
    política mínima de fortaleza. La validación del cliente es solo UX.
    """

    nombre: str
    email: EmailStr
    password: str

    @field_validator("nombre")
    @classmethod
    def _validar_nombre(cls, v: str) -> str:
        nombre = v.strip()
        if len(nombre) < 3:
            raise ValueError("El nombre completo debe tener al menos 3 caracteres.")
        if len(nombre) > 255:
            raise ValueError("El nombre completo no puede superar los 255 caracteres.")
        return nombre

    @field_validator("email")
    @classmethod
    def _validar_dominio(cls, v: str) -> str:
        email = v.strip().lower()
        dominio = email.rsplit("@", 1)[-1]
        permitidos = settings.registro_dominios_list
        if dominio not in permitidos:
            raise ValueError(
                "Solo se permiten correos corporativos de los dominios: "
                f"{', '.join(permitidos)}."
            )
        return email

    @field_validator("password")
    @classmethod
    def _validar_password(cls, v: str) -> str:
        if len(v) < _PASSWORD_MIN_LEN:
            raise ValueError(
                f"La contraseña debe tener al menos {_PASSWORD_MIN_LEN} caracteres."
            )
        if not _RE_MINUSCULA.search(v):
            raise ValueError("La contraseña debe incluir al menos una letra minúscula.")
        if not _RE_MAYUSCULA.search(v):
            raise ValueError("La contraseña debe incluir al menos una letra mayúscula.")
        if not _RE_DIGITO.search(v):
            raise ValueError("La contraseña debe incluir al menos un número.")
        return v


class UserResponse(BaseModel):
    """Datos del usuario autenticado retornados por /me y /login.

    No incluye nunca campos sensibles (hashed_password). El JWT viaja en
    cookie httpOnly, jamás en este body.
    """

    id: uuid.UUID
    email: str
    nombre: str
    rol: str

    model_config = ConfigDict(from_attributes=True)


class LoginResponse(BaseModel):
    """Respuesta del POST /login.

    El JWT se setea como cookie httpOnly en el header Set-Cookie de la
    respuesta. El frontend recibe únicamente `ok` y `user` en el body.
    """

    ok: bool
    user: UserResponse


class RegisterResponse(BaseModel):
    """Respuesta del POST /register.

    Tras un registro exitoso se hace auto-login: el JWT se setea como cookie
    httpOnly (igual que en /login) y el frontend recibe solo `ok` y `user`.
    """

    ok: bool
    user: UserResponse
