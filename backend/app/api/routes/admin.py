"""CRUD de libros y categorías para el panel web.

Todas las rutas exigen JWT (dependencia a nivel de router) y no tienen rate limit.
"""
import aiosqlite
from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.api.deps import get_current_user
from app.db.database import get_db
from app.models.schemas import (
    CategoriaIn,
    CategoriaOut,
    LibroAdminDetailOut,
    LibroAdminOut,
    LibroIn,
    PaginaContenidoOut,
    PaginaIn,
)

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(get_current_user)],
)

_LIBRO_SELECT = """
    SELECT l.id, l.titulo, l.autor, l.categoria_id, l.descripcion, l.anio,
           l.portada_url, l.estado, c.nombre AS categoria_nombre
    FROM libros l
    JOIN categorias c ON c.id = l.categoria_id
"""


# ── Helpers ─────────────────────────────────────────────────────────────


async def _get_libro_detail(
    db: aiosqlite.Connection, libro_id: int
) -> LibroAdminDetailOut | None:
    async with db.execute(_LIBRO_SELECT + " WHERE l.id = ?", (libro_id,)) as cursor:
        libro = await cursor.fetchone()
    if libro is None:
        return None

    async with db.execute(
        """
        SELECT numero_pagina, texto FROM contenido
        WHERE libro_id = ? ORDER BY numero_pagina ASC
        """,
        (libro_id,),
    ) as cursor:
        paginas = await cursor.fetchall()

    return LibroAdminDetailOut(
        **dict(libro),
        paginas=[PaginaContenidoOut(**dict(p)) for p in paginas],
    )


async def _ensure_categoria(db: aiosqlite.Connection, categoria_id: int) -> None:
    async with db.execute(
        "SELECT 1 FROM categorias WHERE id = ?", (categoria_id,)
    ) as cursor:
        if await cursor.fetchone() is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La categoría indicada no existe",
            )


async def _ensure_libro(db: aiosqlite.Connection, libro_id: int) -> None:
    async with db.execute("SELECT 1 FROM libros WHERE id = ?", (libro_id,)) as cursor:
        if await cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Libro no encontrado")


async def _insert_paginas(
    db: aiosqlite.Connection, libro_id: int, paginas: list[PaginaIn]
) -> None:
    await db.executemany(
        "INSERT INTO contenido (libro_id, numero_pagina, texto) VALUES (?, ?, ?)",
        [(libro_id, p.numero_pagina, p.texto) for p in paginas],
    )


# ── Libros ──────────────────────────────────────────────────────────────


@router.get(
    "/libros",
    response_model=list[LibroAdminOut],
    summary="Listar todos los libros (activos e inactivos)",
)
async def listar_libros(db: aiosqlite.Connection = Depends(get_db)):
    async with db.execute(_LIBRO_SELECT + " ORDER BY l.titulo ASC") as cursor:
        rows = await cursor.fetchall()
    return [LibroAdminOut(**dict(r)) for r in rows]


@router.post(
    "/libros",
    response_model=LibroAdminDetailOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear libro con su contenido",
)
async def crear_libro(body: LibroIn, db: aiosqlite.Connection = Depends(get_db)):
    await _ensure_categoria(db, body.categoria_id)

    try:
        cursor = await db.execute(
            """
            INSERT INTO libros
                (titulo, autor, categoria_id, descripcion, anio, portada_url, estado)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                body.titulo,
                body.autor,
                body.categoria_id,
                body.descripcion,
                body.anio,
                body.portada_url,
                body.estado,
            ),
        )
        libro_id = cursor.lastrowid
        await _insert_paginas(db, libro_id, body.paginas or [])
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    return await _get_libro_detail(db, libro_id)


@router.get(
    "/libros/{libro_id}",
    response_model=LibroAdminDetailOut,
    summary="Obtener libro completo con su contenido",
)
async def obtener_libro(libro_id: int, db: aiosqlite.Connection = Depends(get_db)):
    libro = await _get_libro_detail(db, libro_id)
    if libro is None:
        raise HTTPException(status_code=404, detail="Libro no encontrado")
    return libro


@router.put(
    "/libros/{libro_id}",
    response_model=LibroAdminDetailOut,
    summary="Actualizar libro (y opcionalmente reemplazar sus páginas)",
)
async def actualizar_libro(
    libro_id: int, body: LibroIn, db: aiosqlite.Connection = Depends(get_db)
):
    await _ensure_libro(db, libro_id)
    await _ensure_categoria(db, body.categoria_id)

    try:
        await db.execute(
            """
            UPDATE libros
            SET titulo = ?, autor = ?, categoria_id = ?, descripcion = ?,
                anio = ?, portada_url = ?, estado = ?
            WHERE id = ?
            """,
            (
                body.titulo,
                body.autor,
                body.categoria_id,
                body.descripcion,
                body.anio,
                body.portada_url,
                body.estado,
                libro_id,
            ),
        )
        # paginas omitido -> se conserva el contenido; enviado -> se reemplaza todo.
        if body.paginas is not None:
            await db.execute("DELETE FROM contenido WHERE libro_id = ?", (libro_id,))
            await _insert_paginas(db, libro_id, body.paginas)
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    return await _get_libro_detail(db, libro_id)


@router.delete(
    "/libros/{libro_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar libro (sus páginas se borran por ON DELETE CASCADE)",
)
async def eliminar_libro(libro_id: int, db: aiosqlite.Connection = Depends(get_db)):
    cursor = await db.execute("DELETE FROM libros WHERE id = ?", (libro_id,))
    await db.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Libro no encontrado")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ── Categorías ──────────────────────────────────────────────────────────


@router.get(
    "/categorias",
    response_model=list[CategoriaOut],
    summary="Listar categorías",
)
async def listar_categorias(db: aiosqlite.Connection = Depends(get_db)):
    async with db.execute(
        "SELECT id, nombre FROM categorias ORDER BY nombre ASC"
    ) as cursor:
        rows = await cursor.fetchall()
    return [CategoriaOut(**dict(r)) for r in rows]


@router.post(
    "/categorias",
    response_model=CategoriaOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear categoría",
)
async def crear_categoria(
    body: CategoriaIn, db: aiosqlite.Connection = Depends(get_db)
):
    try:
        cursor = await db.execute(
            "INSERT INTO categorias (nombre, descripcion) VALUES (?, ?)",
            (body.nombre, body.descripcion),
        )
        await db.commit()
    except aiosqlite.IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una categoría con ese nombre",
        )
    return CategoriaOut(id=cursor.lastrowid, nombre=body.nombre)


@router.delete(
    "/categorias/{categoria_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar categoría sin libros asociados",
)
async def eliminar_categoria(
    categoria_id: int, db: aiosqlite.Connection = Depends(get_db)
):
    cursor = await db.execute(
        """
        DELETE FROM categorias
        WHERE id = ?
          AND NOT EXISTS (
              SELECT 1 FROM libros WHERE categoria_id = ?
          )
        """,
        (categoria_id, categoria_id),
    )
    await db.commit()
    if cursor.rowcount == 0:
        async with db.execute(
            "SELECT 1 FROM categorias WHERE id = ?", (categoria_id,)
        ) as check_cursor:
            categoria_existe = await check_cursor.fetchone()
        if categoria_existe is None:
            raise HTTPException(status_code=404, detail="Categoría no encontrada")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se puede eliminar la categoría porque tiene libros asociados",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
