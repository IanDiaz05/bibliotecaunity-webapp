import aiosqlite
from app.core.config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    is_admin      INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS categorias (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre      TEXT NOT NULL UNIQUE,
    descripcion TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS libros (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo       TEXT NOT NULL,
    autor        TEXT NOT NULL,
    categoria_id INTEGER NOT NULL,
    descripcion  TEXT,
    anio         INTEGER,
    portada_url  TEXT,
    estado       INTEGER NOT NULL DEFAULT 1,  -- 1 = activo, 0 = inactivo
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (categoria_id) REFERENCES categorias(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS contenido (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    libro_id      INTEGER NOT NULL,
    numero_pagina INTEGER NOT NULL,
    texto         TEXT NOT NULL,
    FOREIGN KEY (libro_id) REFERENCES libros(id) ON DELETE CASCADE,
    UNIQUE (libro_id, numero_pagina)
);
"""

# Los índices van aparte: deben crearse DESPUÉS de las migraciones, porque
# idx_libros_categoria_estado depende de una columna que una BD vieja no tiene.
INDEXES = """
CREATE INDEX IF NOT EXISTS idx_libros_categoria        ON libros(categoria_id);
CREATE INDEX IF NOT EXISTS idx_libros_categoria_estado ON libros(categoria_id, estado);
CREATE INDEX IF NOT EXISTS idx_contenido_libro         ON contenido(libro_id);
"""


async def _column_exists(db: aiosqlite.Connection, table: str, column: str) -> bool:
    # `table` nunca viene de input del usuario: solo nombres fijos de este módulo.
    async with db.execute(f"PRAGMA table_info({table})") as cursor:
        return any(row[1] == column for row in await cursor.fetchall())


async def _migrate(db: aiosqlite.Connection) -> None:
    """Migraciones incrementales para BDs creadas con versiones anteriores.

    CREATE TABLE IF NOT EXISTS no altera tablas existentes, así que cada columna
    nueva se agrega aquí con ALTER TABLE. SQLite no permite ADD COLUMN NOT NULL
    sin DEFAULT: toda columna nueva NOT NULL necesita un valor por defecto.
    """
    if not await _column_exists(db, "libros", "estado"):
        await db.execute(
            "ALTER TABLE libros ADD COLUMN estado INTEGER NOT NULL DEFAULT 1"
        )


async def init_db() -> None:
    async with aiosqlite.connect(settings.DB_PATH) as db:
        await db.execute("PRAGMA foreign_keys = ON")
        await db.executescript(SCHEMA)
        await _migrate(db)
        await db.executescript(INDEXES)
        await db.commit()


async def get_db():
    """Dependencia: abre una conexión por request con row_factory tipo dict."""
    db = await aiosqlite.connect(settings.DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys = ON")
    try:
        yield db
    finally:
        await db.close()