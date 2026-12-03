"""Instancia única del rate limiter.

Vive en su propio módulo (y no en main.py) para que las rutas puedan importarla
sin crear una importación circular con main.py.
"""
import time

from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

# Clave = IP del cliente. Detrás de un proxy inverso habría que leer
# X-Forwarded-For (p. ej. uvicorn --proxy-headers) para no limitar al proxy.
limiter = Limiter(key_func=get_remote_address)


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """429 con `Retry-After` y cuerpo `{"detail": ...}` como el resto de la API.

    El handler por defecto de slowapi solo agrega Retry-After con
    headers_enabled=True, que obliga a todos los endpoints a devolver Response.
    """
    retry_after = 60
    view_limit = getattr(request.state, "view_rate_limit", None)
    if view_limit is not None:
        reset_at, _remaining = limiter.limiter.get_window_stats(view_limit[0], *view_limit[1])
        retry_after = max(1, int(reset_at - time.time()) + 1)

    return JSONResponse(
        status_code=429,
        content={"detail": f"Demasiadas solicitudes ({exc.detail}). Intenta más tarde."},
        headers={"Retry-After": str(retry_after)},
    )
