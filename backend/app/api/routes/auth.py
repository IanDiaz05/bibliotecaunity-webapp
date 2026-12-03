import aiosqlite
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.database import get_db
from app.models.schemas import LoginIn, TokenOut

router = APIRouter(prefix="/auth", tags=["Auth"])

# Hash de relleno: si el usuario no existe se verifica contra él igualmente,
# para que el tiempo de respuesta no revele qué usernames existen.
_DUMMY_HASH = hash_password("contraseña-de-relleno-para-tiempo-constante")


@router.post("/login", response_model=TokenOut, summary="Iniciar sesión")
async def login(body: LoginIn, db: aiosqlite.Connection = Depends(get_db)):
    async with db.execute(
        "SELECT id, password_hash FROM usuarios WHERE username = ?",
        (body.username,),
    ) as cursor:
        user = await cursor.fetchone()

    hashed = user["password_hash"] if user else _DUMMY_HASH
    password_ok = verify_password(body.password, hashed)

    if user is None or not password_ok:
        # Mensaje genérico: no distingue usuario inexistente de contraseña errónea.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
        )

    return TokenOut(
        access_token=create_access_token(str(user["id"])),
        expires_in=settings.JWT_EXPIRE_MINUTES * 60,
    )
