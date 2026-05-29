import uuid
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr

RolAdmin = Literal["admin", "viewer"]


class AdminCreate(BaseModel):
    email: EmailStr
    nombre: str
    password: str
    rol: RolAdmin


class AdminResponse(BaseModel):
    """Schema de respuesta — NUNCA incluye hashed_password."""

    id: uuid.UUID
    email: str
    nombre: str
    rol: str
    activo: bool
    creado_en: datetime
    ultimo_login: datetime | None

    model_config = ConfigDict(from_attributes=True)


class AdminUpdate(BaseModel):
    """Para actualizar datos de admin (todos opcionales)."""

    rol: RolAdmin | None = None
    activo: bool | None = None
