"""Dependencias reutilizables de las rutas."""
import aiosqlite
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError

from app.core.security import decode_token
from app.db.database import get_db

# HTTPBearer (en vez de OAuth2PasswordBearer) porque el login recibe JSON:
# en /docs basta con pegar el access_token en el botón "Authorize".
bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: aiosqlite.Connection = Depends(get_db),
) -> dict:
    if credentials is None:
        raise _unauthorized("No autenticado")

    try:
        payload = decode_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (InvalidTokenError, ValueError):
        raise _unauthorized("Token inválido o expirado")

    # El usuario debe seguir existiendo (pudo borrarse tras emitir el token).
    async with db.execute(
        "SELECT id, username, email FROM usuarios WHERE id = ?", (user_id,)
    ) as cursor:
        user = await cursor.fetchone()

    if user is None:
        raise _unauthorized("Token inválido o expirado")

    return dict(user)
