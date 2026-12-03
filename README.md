# Biblioteca Virtual

Monorepo con la API de la biblioteca virtual de Unity y su panel de administración.

| Carpeta | Contenido |
|---|---|
| `backend/` | API en FastAPI + SQLite: endpoints públicos para Unity y endpoints admin protegidos con JWT. |
| `frontend/` | Panel web en Vue 3 + Vite para gestionar libros y su contenido. |

## Backend

### Puesta en marcha

Desde `backend/`:

```bash
python -m venv .venv
# Windows (PowerShell):  .venv\Scripts\Activate.ps1
# Linux / macOS:         source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env        # Windows: copy .env.example .env
# Editar .env: poner JWT_SECRET y CORS_ORIGINS (ver abajo)

python seed.py              # opcional: datos de ejemplo
python -m app.cli --username admin --email admin@example.com   # crea el primer usuario
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Documentación interactiva en `http://localhost:8000/docs`. Para probar rutas admin desde ahí: haz login en `POST /api/auth/login`, copia el `access_token` y pégalo en el botón **Authorize**.

### Variables de entorno (`backend/.env`)

| Variable | Descripción |
|---|---|
| `JWT_SECRET` | **Obligatoria**, mínimo 32 bytes. Si falta o es corta, la API no arranca. Generar con `python -c "import secrets; print(secrets.token_hex(32))"`. Nunca se commitea. |
| `JWT_EXPIRE_MINUTES` | Vida del token (default `60`). |
| `CORS_ORIGINS` | Orígenes permitidos, separados por comas. Vacío = ninguno. En producción, solo los dominios reales del panel y del build de Unity WebGL. |
| `RATE_LIMIT_PER_MINUTE` | Límite por IP de los endpoints públicos (default `30`). |
| `DB_PATH` | Ruta del archivo SQLite (default `biblioteca.db`). |

### Crear usuarios

No hay registro público: los usuarios del panel solo se crean con el CLI.

```bash
python -m app.cli --username admin --email admin@example.com
```

La contraseña se pide de forma interactiva (mínimo 8 caracteres) para que no quede en el historial de la shell. Si el username o el email ya existen, el script termina con código de salida `1`.

### Endpoints

**Públicos** (sin auth, rate limit por IP; al excederlo responden `429` con `Retry-After`). Su JSON es un contrato fijo con el cliente de Unity: no se agregan ni quitan campos.

| Método | Ruta | Respuesta |
|---|---|---|
| GET | `/api/public/categorias` | `[{ id, nombre }]` |
| GET | `/api/public/categorias/{id}/libros` | `[{ id, titulo, autor, categoria_id, descripcion, anio, portada_url }]` — solo libros activos |
| GET | `/api/public/libros/{id}/contenido` | `{ id, titulo, autor, paginas: [{ numero_pagina, texto }] }` |

**Auth**

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/auth/login` | `{ username, password }` → `{ access_token, token_type, expires_in }`. Error genérico `401 Credenciales inválidas`. |

**Admin** (header `Authorization: Bearer <token>`, sin rate limit)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/admin/libros` | Todos los libros (activos e inactivos) con `estado` y `categoria_nombre`. |
| POST | `/api/admin/libros` | Crea un libro con sus páginas. |
| GET | `/api/admin/libros/{id}` | Libro completo con `paginas`. |
| PUT | `/api/admin/libros/{id}` | Actualiza el libro. Si se envía `paginas`, reemplaza todas; si se omite, se conservan. |
| DELETE | `/api/admin/libros/{id}` | Borra el libro y sus páginas. |
| GET | `/api/admin/categorias` | `[{ id, nombre }]` |
| POST | `/api/admin/categorias` | `{ nombre, descripcion? }`. `409` si el nombre ya existe. |
| DELETE | `/api/admin/categorias/{id}` | Elimina una categoría solo si no tiene libros asociados; `409` si está en uso y `404` si no existe. |

Payload de libro (POST y PUT):

```json
{
  "titulo": "Dune",
  "autor": "Frank Herbert",
  "categoria_id": 1,
  "descripcion": "Un desierto, una especia...",
  "anio": 1965,
  "portada_url": null,
  "estado": 1,
  "paginas": [
    { "numero_pagina": 1, "texto": "<p>En el planeta Arrakis...</p>" }
  ]
}
```

Validaciones: `titulo` y `autor` no vacíos, `anio` entre 0 y 2100 o `null`, `estado` 0 o 1, `numero_pagina` > 0 y sin repetir, `texto` no vacío. Una `categoria_id` inexistente devuelve `400`.

### Decisiones

- **Libros inactivos** (`estado = 0`): no aparecen en el listado público y su endpoint de contenido responde `404`, igual que un libro inexistente, para que un ID adivinado no exponga contenido retirado. Siguen visibles en las rutas admin.
- **Migraciones**: `init_db()` agrega columnas nuevas con `ALTER TABLE` si la BD es de una versión anterior (ver `app/db/database.py`). Una BD existente se actualiza sola al arrancar.
- **Rate limit**: la clave es la IP del cliente. Si la API queda detrás de un proxy inverso, arranca uvicorn con `--forwarded-allow-ips <IP del proxy>` para que use la IP real del cliente (de `X-Forwarded-For`) y no limite al proxy.
- **`usuarios.is_admin`**: la columna existe por compatibilidad pero no se usa; cualquier usuario creado con el CLI accede al panel.

## Frontend

Panel de administración: login, lista de libros y editor de libros con páginas en texto enriquecido.

### Puesta en marcha

Requiere Node 20.19+ (o 22.12+) y el backend corriendo. Desde `frontend/`:

```bash
npm install
cp .env.example .env        # Windows: copy .env.example .env
npm run dev                 # http://localhost:5173
```

`VITE_API_URL` en `frontend/.env` es la URL del backend (default `http://localhost:8000`). El origen del panel debe estar en `CORS_ORIGINS` del backend.

Para producción: `npm run build` genera `frontend/dist/`, que se sirve como sitio estático. El servidor debe redirigir cualquier ruta a `index.html` (el router usa historial HTML5).

### Stack

Vue 3, Vite, vue-router, Pinia, Tailwind por CDN (sin build de CSS), iconos de [`@lucide/vue`](https://lucide.dev) (sucesor oficial de `lucide-vue-next`, que está deprecado), Tiptap para el editor y DOMPurify. Las peticiones usan `fetch` nativo (`src/api/client.js`).

### Rutas

| Ruta | Vista |
|---|---|
| `/login` | Inicio de sesión. |
| `/` | Lista de libros (activos e inactivos). |
| `/libros/nuevo` | Crear libro. |
| `/libros/:id` | Editar o eliminar libro. |

Sin sesión, cualquier ruta redirige a `/login` y, tras iniciar sesión, vuelve a la página pedida. Si el backend responde `401` (token vencido o inválido), se cierra la sesión y se pide iniciar de nuevo.

### Contenido de las páginas

- Cada página se edita con Tiptap y se guarda como **HTML** (`editor.getHTML()`) en `paginas[].texto`.
- El editor solo permite negrita, itálica, títulos H1/H2, listas y citas. El resto de formatos de Tiptap está desactivado para que no aparezcan etiquetas que el panel no muestra.
- Etiquetas que puede generar: `<p>`, `<strong>`, `<em>`, `<h1>`, `<h2>`, `<ul>`, `<ol>`, `<li>`, `<blockquote>`, `<br>`. El cliente de Unity debe convertirlas a su sistema de rich text.
- `numero_pagina` se calcula por la posición de la página al guardar; las páginas se reordenan con las flechas.
- La vista previa renderiza el HTML con `v-html` **solo después de sanitizarlo con DOMPurify**.

### Seguridad

- El token se guarda en `localStorage` (aceptable para este proyecto; en un producto real se usaría una cookie `httpOnly` + `SameSite`). Nunca se escribe en consola.
- Validación local antes de enviar: título y autor obligatorios, categoría seleccionada, año entre 0 y 2100, URL de portada `http(s)`, al menos una página y ninguna vacía. Los errores del backend también se muestran.
- La redirección tras el login solo acepta rutas internas.
