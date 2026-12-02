import asyncio
import aiosqlite

from app.core.config import settings
from app.db.database import init_db


async def seed() -> None:
    await init_db()

    async with aiosqlite.connect(settings.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys = ON")

        async with db.execute("SELECT COUNT(*) AS c FROM categorias") as cur:
            if (await cur.fetchone())["c"] > 0:
                print("La base de datos ya tiene datos. Seed omitido.")
                return

        # Categorías
        await db.executemany(
            "INSERT INTO categorias (nombre, descripcion) VALUES (?, ?)",
            [
                ("Ciencia Ficción", "Futuros posibles y tecnología."),
                ("Fantasía", "Mundos mágicos y criaturas fantásticas."),
                ("Clásicos", "Obras atemporales de la literatura."),
            ],
        )
        await db.commit()

        async with db.execute("SELECT id, nombre FROM categorias") as cur:
            cats = {r["nombre"]: r["id"] for r in await cur.fetchall()}

        # Libros
        await db.executemany(
            """INSERT INTO libros
               (titulo, autor, categoria_id, descripcion, anio, portada_url)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [
                ("Dune", "Frank Herbert", cats["Ciencia Ficción"],
                 "Un desierto, una especia, un destino.", 1965, None),
                ("Neuromante", "William Gibson", cats["Ciencia Ficción"],
                 "El inicio del cyberpunk.", 1984, None),
                ("El Hobbit", "J.R.R. Tolkien", cats["Fantasía"],
                 "Un viaje inesperado.", 1937, None),
                ("La Odisea", "Homero", cats["Clásicos"],
                 "El regreso de Ulises a Ítaca.", None, None),
            ],
        )
        await db.commit()

        async with db.execute("SELECT id, titulo FROM libros") as cur:
            libros = {r["titulo"]: r["id"] for r in await cur.fetchall()}

        # Contenido (por página)
        paginas = {
            "Dune": [
                "En el planeta Arrakis, el agua es el bien más preciado...",
                "Paul Atreides observaba los cielos rojizos con inquietud...",
            ],
            "Neuromante": [
                "El cielo tenía el color de un televisor sintonizado en un canal muerto...",
            ],
            "El Hobbit": [
                "En un agujero en el suelo vivía un hobbit...",
                "Gandalf llegó al amanecer con una propuesta inesperada...",
            ],
            "La Odisea": [
                "Háblame, oh Musa, del hombre de muchos recursos...",
            ],
        }

        contenido = []
        for titulo, textos in paginas.items():
            for i, texto in enumerate(textos, start=1):
                contenido.append((libros[titulo], i, texto))

        await db.executemany(
            "INSERT INTO contenido (libro_id, numero_pagina, texto) VALUES (?, ?, ?)",
            contenido,
        )
        await db.commit()

    print("Seed completado. Datos listos para probar.")


if __name__ == "__main__":
    asyncio.run(seed())