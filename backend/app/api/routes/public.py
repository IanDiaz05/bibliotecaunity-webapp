import aiosqlite
from fastapi import APIRouter, Depends, HTTPException

from app.db.database import get_db
from app.models.schemas import (
    CategoriaOut,
    LibroContenidoOut,
    LibroMetadataOut,
    PaginaContenidoOut,
)

router = APIRouter(prefix="/public", tags=["Público"])


# ── 1. Listar categorías ────────────────────────────────────────────────
@router.get(
    "/categorias",
    response_model=list[CategoriaOut],
    summary="Listar todas las categorías",
)
async def listar_categorias(db: aiosqlite.Connection = Depends(get_db)):
    async with db.execute(
        "SELECT id, nombre FROM categorias ORDER BY nombre ASC"
    ) as cursor:
        rows = await cursor.fetchall()
    return [CategoriaOut.model_validate(dict(r)) for r in rows]


# ── 2. Listar libros por categoría (sin contenido) ─────────────────────
@router.get(
    "/categorias/{categoria_id}/libros",
    response_model=list[LibroMetadataOut],
    summary="Listar metadatos de libros por categoría",
)
async def listar_libros_por_categoria(
    categoria_id: int, db: aiosqlite.Connection = Depends(get_db)
):
    async with db.execute(
        "SELECT 1 FROM categorias WHERE id = ?", (categoria_id,)
    ) as cursor:
        if await cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Categoría no encontrada")

    async with db.execute(
        """
        SELECT id, titulo, autor, categoria_id, descripcion, anio, portada_url
        FROM libros
        WHERE categoria_id = ?
        ORDER BY titulo ASC
        """,
        (categoria_id,),
    ) as cursor:
        rows = await cursor.fetchall()

    return [LibroMetadataOut.model_validate(dict(r)) for r in rows]


# ── 3. Contenido completo de un libro ──────────────────────────────────
@router.get(
    "/libros/{libro_id}/contenido",
    response_model=LibroContenidoOut,
    summary="Obtener el contenido completo de un libro",
)
async def obtener_contenido_libro(
    libro_id: int, db: aiosqlite.Connection = Depends(get_db)
):
    async with db.execute(
        "SELECT id, titulo, autor FROM libros WHERE id = ?", (libro_id,)
    ) as cursor:
        libro = await cursor.fetchone()

    if libro is None:
        raise HTTPException(status_code=404, detail="Libro no encontrado")

    async with db.execute(
        """
        SELECT numero_pagina, texto
        FROM contenido
        WHERE libro_id = ?
        ORDER BY numero_pagina ASC
        """,
        (libro_id,),
    ) as cursor:
        paginas = await cursor.fetchall()

    return LibroContenidoOut(
        id=libro["id"],
        titulo=libro["titulo"],
        autor=libro["autor"],
        paginas=[
            PaginaContenidoOut(
                numero_pagina=p["numero_pagina"], texto=p["texto"]
            )
            for p in paginas
        ],
    )