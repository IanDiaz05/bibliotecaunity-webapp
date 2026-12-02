from pydantic import BaseModel, ConfigDict


class CategoriaOut(BaseModel):
    id: int
    nombre: str

    model_config = ConfigDict(from_attributes=True)


class LibroMetadataOut(BaseModel):
    id: int
    titulo: str
    autor: str
    categoria_id: int
    descripcion: str | None = None
    anio: int | None = None
    portada_url: str | None = None

    model_config = ConfigDict(from_attributes=True)


class PaginaContenidoOut(BaseModel):
    numero_pagina: int
    texto: str


class LibroContenidoOut(BaseModel):
    id: int
    titulo: str
    autor: str
    paginas: list[PaginaContenidoOut]