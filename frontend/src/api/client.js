/**
 * Wrapper mínimo sobre fetch:
 *  - agrega `Authorization: Bearer <token>` si hay sesión;
 *  - ante un 401 en rutas protegidas, cierra sesión y redirige a /login;
 *  - normaliza todos los errores a ApiError { status, detail }.
 */
import router from "../router";
import { useAuthStore } from "../stores/auth";

const BASE_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(status, detail) {
    super(detail);
    this.status = status;
    this.detail = detail;
  }
}

const FIELD_LABELS = {
  titulo: "Título",
  autor: "Autor",
  categoria_id: "Categoría",
  descripcion: "Descripción",
  anio: "Año",
  portada_url: "URL de portada",
  estado: "Estado",
  paginas: "Páginas",
  numero_pagina: "Número de página",
  texto: "Texto",
  nombre: "Nombre",
  username: "Usuario",
  password: "Contraseña",
};

// FastAPI devuelve `detail` como string o, en errores 422, como lista de
// { loc, msg }. Se convierte a un mensaje legible.
function formatDetail(detail, status) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((e) => {
        const loc = (e.loc || []).filter((p) => p !== "body");
        const field = loc
          .map((p) => (typeof p === "number" ? `#${p + 1}` : FIELD_LABELS[p] || p))
          .join(" › ");
        const msg = (e.msg || "").replace(/^Value error, /, "");
        return field ? `${field}: ${msg}` : msg;
      })
      .join("\n");
  }
  return `Error inesperado del servidor (${status})`;
}

async function request(path, { method = "GET", body, auth = true } = {}) {
  const store = useAuthStore();
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (auth && store.token) headers.Authorization = `Bearer ${store.token}`;

  let res;
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(0, "No se pudo conectar con el servidor. ¿Está corriendo el backend?");
  }

  if (res.status === 204) return null;

  let data = null;
  try {
    data = await res.json();
  } catch {
    /* respuesta sin JSON */
  }

  if (!res.ok) {
    if (res.status === 401 && auth) {
      store.logout();
      const current = router.currentRoute.value;
      if (current.name !== "login") {
        router.push({ name: "login", query: { redirect: current.fullPath, expired: "1" } });
      }
    }
    throw new ApiError(res.status, formatDetail(data?.detail, res.status));
  }
  return data;
}

export const authApi = {
  login: (username, password) =>
    request("/api/auth/login", { method: "POST", body: { username, password }, auth: false }),
};

export const librosApi = {
  list: () => request("/api/admin/libros"),
  get: (id) => request(`/api/admin/libros/${id}`),
  create: (payload) => request("/api/admin/libros", { method: "POST", body: payload }),
  update: (id, payload) => request(`/api/admin/libros/${id}`, { method: "PUT", body: payload }),
  remove: (id) => request(`/api/admin/libros/${id}`, { method: "DELETE" }),
};

export const categoriasApi = {
  list: () => request("/api/admin/categorias"),
  create: (payload) => request("/api/admin/categorias", { method: "POST", body: payload }),
  remove: (id) => request(`/api/admin/categorias/${id}`, { method: "DELETE" }),
};
