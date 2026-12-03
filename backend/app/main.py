import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded

from app.api.routes import admin, auth, public
from app.core.config import settings
from app.core.limiter import limiter, rate_limit_exceeded_handler
from app.db.database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Inicializando base de datos en %s", settings.DB_PATH)
    await init_db()
    logger.info("Base de datos lista.")
    yield
    logger.info("Servidor detenido.")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "API de la biblioteca virtual: endpoints públicos para el cliente de Unity "
        "y endpoints admin (JWT) para el panel web."
    ),
    lifespan=lifespan,
)

# Rate limit (solo se aplica a las rutas decoradas con @limiter.limit).
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# CORS: orígenes leídos de CORS_ORIGINS en .env. Sin comodín; vacío = ninguno.
if not settings.cors_origins_list:
    logger.warning("CORS_ORIGINS está vacío: ningún origen del navegador podrá llamar a la API.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,  # JWT en header Authorization, no cookies
    allow_methods=["*"],
    allow_headers=["*"],
)


# Middleware simple de logging de requests
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    logger.info(
        "%s %s -> %s (%.2f ms)",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    return response


# Rutas
app.include_router(public.router, prefix=settings.API_PREFIX)
app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(admin.router, prefix=settings.API_PREFIX)


@app.get("/", tags=["Root"])
async def root():
    return {
        "app": settings.APP_NAME,
        "docs": "/docs",
        "api_prefix": settings.API_PREFIX,
    }