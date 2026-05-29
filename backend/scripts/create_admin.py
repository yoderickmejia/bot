"""Crea un administrador del portal desde la línea de comandos.

Uso desde Docker:
    docker compose run --rm backend python -m scripts.create_admin \\
        rafael@dwn.com.do "Rafael Castillo" mipassword123 admin

Uso local (sin Docker, con .env configurado):
    python -m scripts.create_admin <email> <nombre> <password> <rol>

Roles válidos: admin, viewer
"""
import asyncio
import sys

from sqlalchemy import select

from app.core.security import hash_password
from app.db.postgres import AsyncSessionLocal, engine
from app.models.admin import Admin


async def crear_admin(email: str, nombre: str, password: str, rol: str) -> None:
    if rol not in ("admin", "viewer"):
        sys.exit(f"ERROR: rol inválido '{rol}'. Usá 'admin' o 'viewer'.")
    if len(password) < 8:
        sys.exit("ERROR: el password debe tener al menos 8 caracteres.")

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Admin).where(Admin.email == email))
        existing = result.scalar_one_or_none()
        if existing is not None:
            sys.exit(f"ERROR: ya existe un admin con email {email}")

        admin = Admin(
            email=email,
            nombre=nombre,
            hashed_password=hash_password(password),
            rol=rol,
            activo=True,
        )
        session.add(admin)
        await session.commit()
        print(f"✓ Admin creado: {email} ({nombre}) con rol {rol}")


async def main() -> None:
    if len(sys.argv) != 5:
        print(__doc__)
        sys.exit(1)
    try:
        await crear_admin(*sys.argv[1:])
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
