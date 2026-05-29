import uuid

from pydantic import BaseModel, ConfigDict, EmailStr


class LoginRequest(BaseModel):
    """Credenciales de login para el portal admin."""

    email: EmailStr
    password: str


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
