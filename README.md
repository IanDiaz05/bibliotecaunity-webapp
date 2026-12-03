# Biblioteca Virtual

Monorepo con la API de la biblioteca virtual de Unity y su panel de administración.

| Carpeta | Contenido |
|---|---|
| `backend/` | API en FastAPI + SQLite: endpoints públicos para Unity y endpoints admin protegidos con JWT. |
| `frontend/` | Panel web en Vue 3 + Vite para gestionar libros y su contenido. |

## Backend

### Puesta en marcha

Desde la raíz del repositorio:

```bash
copy .env.example .env       # Windows: PowerShell
# Linux / macOS: cp .env.example .env
# Edita .env y genera JWT_SECRET (ver abajo).

cd backend
python -m venv .venv
# Windows (PowerShell):  .venv\Scripts\Activate.ps1
# Linux / macOS:         source .venv/bin/activate
pip install -r requirements.txt

python seed.py              # opcional: datos de ejemplo
python -m app.cli --username admin --email admin@example.com   # crea el primer usuario
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Documentación interactiva en `http://localhost:8000/docs`. Para probar rutas admin desde ahí: haz login en `POST /api/auth/login`, copia el `access_token` y pégalo en el botón **Authorize**.

### Variables de entorno (`.env` en la raíz)

| Variable | Descripción |
|---|---|
| `JWT_SECRET` | **Obligatoria**, mínimo 32 bytes. Si falta o es corta, la API no arranca. Generar con `python -c "import secrets; print(secrets.token_hex(32))"`. Nunca se commitea. |
| `JWT_EXPIRE_MINUTES` | Vida del token (default `60`). |
| `CORS_ORIGINS` | Orígenes permitidos, separados por comas. En producción, incluye los dominios reales del panel y, si aplica, del build de Unity WebGL. |
| `RATE_LIMIT_PER_MINUTE` | Límite por IP de los endpoints públicos (default `30`). |
| `DB_PATH` | Ruta del archivo SQLite (default `biblioteca.db`; Compose usa `/data/biblioteca.db` en producción). |
| `VITE_API_URL` | URL pública del backend, sin barra final. Vite la incorpora al compilar el panel. |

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

Requiere Node 20.19+ (o 22.12+) y el backend corriendo. Desde la raíz, crea el `.env` compartido como se indica arriba, y desde `frontend/`:

```bash
npm install
npm run dev                 # http://localhost:5173
```

Para desarrollo local, configura `VITE_API_URL=http://localhost:8000` y `CORS_ORIGINS=http://localhost:5173` en el `.env` de la raíz.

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

## Despliegue de producción con Dokploy

1. Copia `.env.example` a `.env` en la raíz del repositorio y configura `JWT_SECRET`, `VITE_API_URL` y `CORS_ORIGINS`. Genera un secreto con `python -c "import secrets; print(secrets.token_hex(32))"`. `VITE_API_URL` debe ser la URL HTTPS pública de la API; `CORS_ORIGINS` debe incluir el origen HTTPS del panel y cualquier origen de Unity WebGL.
2. En Dokploy, despliega el archivo `docker-compose.prod.yml`. La red externa `dokploy-network` debe existir (Dokploy normalmente la crea). El `.env` raíz se carga en el backend como variables de entorno y `VITE_API_URL` se usa como argumento de build del frontend.
3. En los dominios de Dokploy, asigna manualmente el dominio del panel al servicio `biblioteca-frontend`, puerto `8080`, y el dominio del backend al servicio `biblioteca-api`, puerto `8000`. Los servicios no publican puertos directamente al host: Dokploy enruta el tráfico por `dokploy-network`.
4. En Cloudflare, conserva el proxy habilitado para ambos registros y configura SSL/TLS en **Full (strict)**. Usa HTTPS en los dos dominios; actualiza `VITE_API_URL` y `CORS_ORIGINS` si cambian y vuelve a desplegar para reconstruir el frontend.

SQLite persiste en el volumen Docker `biblioteca-data`. Para crear el primer usuario administrador en el contenedor desplegado:

```bash
docker compose -f docker-compose.prod.yml exec biblioteca-api python -m app.cli --username admin --email admin@example.com
```

El backend confía en los encabezados de proxy de Uvicorn para obtener la IP del cliente detrás de Dokploy/Cloudflare y aplicar el rate limit por IP. Por eso el puerto `8000` no se publica directamente; enruta la API exclusivamente a través del proxy de Dokploy.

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
