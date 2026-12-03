from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

# ════════════════════════════════════════════════════════════════════════
# Públicos — CONTRATO INMUTABLE: no agregar ni quitar campos.
# ════════════════════════════════════════════════════════════════════════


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


# ════════════════════════════════════════════════════════════════════════
# Auth
# ════════════════════════════════════════════════════════════════════════

class LoginIn(BaseModel):
    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class TokenOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int  # segundos


class UsuarioOut(BaseModel):
    """Nunca incluye password_hash."""

    id: int
    username: str
    email: str


# ════════════════════════════════════════════════════════════════════════
# Admin
# ════════════════════════════════════════════════════════════════════════


class CategoriaIn(BaseModel):
    nombre: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    descripcion: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None

    @field_validator("descripcion")
    @classmethod
    def _vacio_a_none(cls, v: str | None) -> str | None:
        return v or None


class PaginaIn(BaseModel):
    numero_pagina: int = Field(gt=0)
    # HTML del editor: no se le quitan espacios, pero no puede estar en blanco.
    texto: str = Field(min_length=1, max_length=200_000)

    @field_validator("texto")
    @classmethod
    def _no_en_blanco(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El texto de la página no puede estar vacío")
        return v


class LibroIn(BaseModel):
    """Payload de POST y PUT /api/admin/libros.

    En PUT, `paginas` omitido (o null) conserva el contenido actual; si se
    envía, reemplaza todas las páginas del libro.
    """

    titulo: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    autor: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    categoria_id: int = Field(gt=0)
    descripcion: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None = None
    anio: int | None = Field(default=None, ge=0, le=2100)
    portada_url: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None
    estado: Literal[0, 1] = 1
    paginas: list[PaginaIn] | None = None

    @field_validator("descripcion", "portada_url")
    @classmethod
    def _vacio_a_none(cls, v: str | None) -> str | None:
        return v or None

    @model_validator(mode="after")
    def _paginas_unicas(self):
        if self.paginas:
            numeros = [p.numero_pagina for p in self.paginas]
            if len(numeros) != len(set(numeros)):
                raise ValueError("numero_pagina no puede repetirse")
        return self


class LibroAdminOut(LibroMetadataOut):
    estado: int
    categoria_nombre: str


class LibroAdminDetailOut(LibroAdminOut):
    paginas: list[PaginaContenidoOut]
