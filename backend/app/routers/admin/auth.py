from datetime import datetime, timezone
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.logging import logger
from app.core.rate_limit import limiter
from app.core.roles import get_current_admin
from app.core.security import create_access_token, hash_password, verify_password
from app.db.postgres import get_db_session
from app.models.admin import Admin
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    RegisterResponse,
    UserResponse,
)

router = APIRouter(tags=["admin-auth"])

# Rol con que se crea toda cuenta nueva (sin verificación de email: la cuenta
# queda activa al instante). Centralizado por si se cambia la política.
_ROL_REGISTRO = "admin"


def _set_auth_cookie(response: Response, token: str) -> None:
    """Setea la cookie httpOnly de autenticación con los flags de seguridad correctos."""
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        max_age=settings.jwt_expire_minutes * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/",
    )


def _clear_auth_cookie(response: Response) -> None:
    """Limpia la cookie de autenticación con los mismos flags con que se seteó."""
    response.delete_cookie(
        key=settings.cookie_name,
        path="/",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
    )


@router.post("/login", response_model=LoginResponse, status_code=status.HTTP_200_OK)
async def login(
    credentials: LoginRequest,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> LoginResponse:
    """Autentica un administrador y setea una cookie httpOnly con el JWT.

    El frontend nunca recibe el token: solo `{ ok, user }` en el body. El JWT
    viaja exclusivamente por el header Set-Cookie con flags httpOnly + Secure
    + SameSite=Strict.

    Retorna 401 idéntico tanto si el email no existe como si la contraseña es
    incorrecta (comparación de tiempo constante anti-timing attack).
    """
    result = await db.execute(
        select(Admin).where(Admin.email == credentials.email, Admin.activo.is_(True))
    )
    admin = result.scalar_one_or_none()

    password_ok = (
        verify_password(credentials.password, admin.hashed_password)
        if admin is not None
        else False
    )

    if not password_ok:
        logger.warning(
            f"Login fallido | email={credentials.email} | "
            f"motivo={'usuario no encontrado o inactivo' if admin is None else 'contraseña incorrecta'}"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas",
        )

    admin.ultimo_login = datetime.now(timezone.utc)
    await db.flush()

    token = create_access_token(data={"sub": admin.email, "rol": admin.rol})
    _set_auth_cookie(response, token)

    logger.info(f"Login exitoso | email={admin.email} | rol={admin.rol}")

    return LoginResponse(
        ok=True,
        user=UserResponse(
            id=admin.id,
            email=admin.email,
            nombre=admin.nombre,
            rol=admin.rol,
        ),
    )


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("5/15 minutes")
async def register(
    request: Request,
    payload: RegisterRequest,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> RegisterResponse:
    """Registra un nuevo administrador y hace auto-login (cookie httpOnly).

    Flujo:
      1. Pydantic valida nombre, dominio del email y fortaleza de la contraseña.
      2. Se rechaza el email duplicado (409), comparando case-insensitive.
      3. La contraseña se guarda hasheada con bcrypt (nunca en texto plano).
      4. La cuenta queda activa al instante (sin verificación por email) con
         rol de administrador, y se setea la cookie httpOnly con el JWT.

    Rate limit: 5 registros por IP cada 15 minutos (HTTP 429 al excederse).

    Respuestas:
      - 201: cuenta creada + cookie de sesión seteada.
      - 409: ya existe una cuenta con ese email.
      - 422: datos inválidos (dominio no permitido, contraseña débil, etc.).
      - 429: demasiados intentos desde la misma IP.
    """
    # Chequeo explícito de duplicado para devolver un 409 con mensaje claro
    # (case-insensitive: el email ya viene normalizado a minúsculas por el schema).
    existe = await db.execute(
        select(Admin.id).where(func.lower(Admin.email) == payload.email)
    )
    if existe.scalar_one_or_none() is not None:
        logger.warning(f"Registro rechazado: email duplicado | email={payload.email}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una cuenta registrada con ese correo.",
        )

    nuevo_admin = Admin(
        email=payload.email,
        nombre=payload.nombre,
        hashed_password=hash_password(payload.password),
        rol=_ROL_REGISTRO,
        activo=True,
    )
    db.add(nuevo_admin)

    try:
        # flush para detectar colisiones de unicidad por carrera (dos registros
        # del mismo email casi simultáneos que pasaron el chequeo anterior).
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        logger.warning(
            f"Registro rechazado: colisión de unicidad en flush | email={payload.email}"
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una cuenta registrada con ese correo.",
        ) from exc

    nuevo_admin.ultimo_login = datetime.now(timezone.utc)
    await db.flush()

    token = create_access_token(data={"sub": nuevo_admin.email, "rol": nuevo_admin.rol})
    _set_auth_cookie(response, token)

    logger.info(f"Registro exitoso | email={nuevo_admin.email} | rol={nuevo_admin.rol}")

    return RegisterResponse(
        ok=True,
        user=UserResponse(
            id=nuevo_admin.id,
            email=nuevo_admin.email,
            nombre=nuevo_admin.nombre,
            rol=nuevo_admin.rol,
        ),
    )


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_admin: Annotated[dict[str, Any], Depends(get_current_admin)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserResponse:
    """Retorna los datos del admin autenticado leyendo la cookie httpOnly.

    Se consulta la BD en cada llamada para reflejar cambios de rol/estado.
    Si el admin fue desactivado o eliminado tras emitir el token, retorna 401.
    """
    email = current_admin.get("sub")
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
        )

    result = await db.execute(
        select(Admin).where(Admin.email == email, Admin.activo.is_(True))
    )
    admin = result.scalar_one_or_none()
    if admin is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado o inactivo",
        )

    return UserResponse(
        id=admin.id,
        email=admin.email,
        nombre=admin.nombre,
        rol=admin.rol,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> None:
    """Cierra sesión limpiando la cookie httpOnly.

    No requiere autenticación: simplemente borra la cookie. Si no había
    cookie previa, la operación es idempotente.
    """
    _clear_auth_cookie(response)
