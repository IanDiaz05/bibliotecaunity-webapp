<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";
import { onBeforeRouteLeave, useRouter } from "vue-router";
import { ArrowDown, ArrowLeft, ArrowUp, CircleAlert, Plus, Save, Trash2, X } from "@lucide/vue";

import AppButton from "../components/AppButton.vue";
import BookForm from "../components/BookForm.vue";
import RichTextEditor from "../components/RichTextEditor.vue";
import { categoriasApi, librosApi } from "../api/client";

// Misma vista para crear (/libros/nuevo) y editar (/libros/:id).
const props = defineProps({ id: { type: String, default: null } });
const router = useRouter();
const isEdit = computed(() => props.id !== null);

const form = ref({
  titulo: "",
  autor: "",
  categoria_id: null,
  descripcion: "",
  anio: "",
  portada_url: "",
  estado: 1,
});
// Cada página lleva una `key` estable para que Vue no recree los editores al reordenar.
let nextKey = 1;
const newPage = (texto = "") => ({ key: nextKey++, texto });
const paginas = ref([newPage()]);
const categorias = ref([]);

const loading = ref(true);
const loadError = ref("");
const notFound = ref(false);
const saving = ref(false);
const deleting = ref(false);
const saveError = ref("");
const errors = reactive({});
const errorBanner = ref(null);

// ── Cambios sin guardar ─────────────────────────────────────────────────
const snapshot = ref("");
const serialize = () => JSON.stringify([form.value, paginas.value.map((p) => p.texto)]);
const dirty = computed(() => !loading.value && snapshot.value !== "" && serialize() !== snapshot.value);
let skipLeaveGuard = false;

onBeforeRouteLeave(() => {
  if (!skipLeaveGuard && dirty.value) {
    return window.confirm("Hay cambios sin guardar. ¿Salir de todos modos?");
  }
});
function onBeforeUnload(e) {
  if (dirty.value) e.preventDefault();
}
window.addEventListener("beforeunload", onBeforeUnload);
onBeforeUnmount(() => window.removeEventListener("beforeunload", onBeforeUnload));

// ── Carga ───────────────────────────────────────────────────────────────
async function load() {
  loading.value = true;
  loadError.value = "";
  try {
    const [cats, libro] = await Promise.all([
      categoriasApi.list(),
      isEdit.value ? librosApi.get(props.id) : Promise.resolve(null),
    ]);
    categorias.value = cats;
    if (libro) {
      form.value = {
        titulo: libro.titulo,
        autor: libro.autor,
        categoria_id: libro.categoria_id,
        descripcion: libro.descripcion ?? "",
        anio: libro.anio ?? "",
        portada_url: libro.portada_url ?? "",
        estado: libro.estado,
      };
      paginas.value = libro.paginas.length ? libro.paginas.map((p) => newPage(p.texto)) : [newPage()];
    }
  } catch (e) {
    if (e.status === 404) notFound.value = true;
    else loadError.value = e.detail;
  } finally {
    loading.value = false;
    snapshot.value = serialize();
  }
}
onMounted(load);

function onCategoriaCreated(cat) {
  categorias.value = [...categorias.value, cat].sort((a, b) => a.nombre.localeCompare(b.nombre));
}

function onCategoriaDeleted(categoriaId) {
  categorias.value = categorias.value.filter((cat) => cat.id !== categoriaId);
  if (form.value.categoria_id === categoriaId) form.value.categoria_id = null;
}

// ── Páginas ─────────────────────────────────────────────────────────────
function addPage() {
  paginas.value.push(newPage());
}
function removePage(index) {
  const pagina = paginas.value[index];
  if (!isBlank(pagina.texto) && !window.confirm(`¿Eliminar la página ${index + 1}? Su contenido se perderá.`)) return;
  paginas.value.splice(index, 1);
}
function movePage(index, delta) {
  const target = index + delta;
  if (target < 0 || target >= paginas.value.length) return;
  const list = paginas.value;
  [list[index], list[target]] = [list[target], list[index]];
}

// ── Validación local ────────────────────────────────────────────────────
function isBlank(html) {
  // Tiptap deja "<p></p>" en un editor vacío: se mira solo el texto visible.
  return !new DOMParser().parseFromString(html || "", "text/html").body.textContent.trim();
}

function validate() {
  for (const k of Object.keys(errors)) delete errors[k];
  const f = form.value;
  if (!f.titulo.trim()) errors.titulo = "El título es obligatorio.";
  if (!f.autor.trim()) errors.autor = "El autor es obligatorio.";
  if (!f.categoria_id) errors.categoria_id = "Selecciona una categoría.";
  if (f.anio !== "" && f.anio !== null) {
    const n = Number(f.anio);
    if (!Number.isInteger(n) || n < 0 || n > 2100) errors.anio = "Año entre 0 y 2100.";
  }
  if (f.portada_url.trim()) {
    try {
      const u = new URL(f.portada_url.trim());
      if (!["http:", "https:"].includes(u.protocol)) throw new Error();
    } catch {
      errors.portada_url = "Debe ser una URL http(s) válida.";
    }
  }
  if (paginas.value.length === 0) errors.paginas = "El libro necesita al menos una página.";
  else {
    const vacias = paginas.value.map((p, i) => (isBlank(p.texto) ? i + 1 : null)).filter(Boolean);
    if (vacias.length) errors.paginas = `Páginas vacías: ${vacias.join(", ")}. Escribe contenido o elimínalas.`;
  }
  return Object.keys(errors).length === 0;
}

// Tras el primer intento fallido de guardar, los errores se recalculan en
// vivo para que desaparezcan en cuanto el usuario corrige cada campo.
const VALIDATION_MSG = "Revisa los campos marcados antes de guardar.";
const attempted = ref(false);
watch(
  [form, paginas],
  () => {
    if (attempted.value && validate() && saveError.value === VALIDATION_MSG) saveError.value = "";
  },
  { deep: true },
);

function buildPayload() {
  const f = form.value;
  return {
    titulo: f.titulo.trim(),
    autor: f.autor.trim(),
    categoria_id: f.categoria_id,
    descripcion: f.descripcion.trim() || null,
    anio: f.anio === "" || f.anio === null ? null : Number(f.anio),
    portada_url: f.portada_url.trim() || null,
    estado: f.estado,
    // numero_pagina se calcula por posición; no se edita a mano.
    paginas: paginas.value.map((p, i) => ({ numero_pagina: i + 1, texto: p.texto })),
  };
}

async function showError(message) {
  saveError.value = message;
  await nextTick();
  errorBanner.value?.scrollIntoView({ behavior: "smooth", block: "center" });
}

// ── Acciones ────────────────────────────────────────────────────────────
async function save() {
  saveError.value = "";
  attempted.value = true;
  if (!validate()) {
    showError(VALIDATION_MSG);
    return;
  }
  saving.value = true;
  try {
    if (isEdit.value) await librosApi.update(props.id, buildPayload());
    else await librosApi.create(buildPayload());
    skipLeaveGuard = true;
    router.push({ name: "books" });
  } catch (e) {
    showError(e.detail);
  } finally {
    saving.value = false;
  }
}

async function deleteBook() {
  if (!window.confirm(`¿Eliminar "${form.value.titulo}" y todas sus páginas? Esta acción no se puede deshacer.`)) return;
  deleting.value = true;
  saveError.value = "";
  try {
    await librosApi.remove(props.id);
    skipLeaveGuard = true;
    router.push({ name: "books" });
  } catch (e) {
    showError(e.detail);
  } finally {
    deleting.value = false;
  }
}

function cancel() {
  router.push({ name: "books" });
}
</script>

<template>
  <div class="min-h-screen pb-28">
    <nav class="border-b border-slate-200 bg-white">
      <div class="mx-auto flex h-14 max-w-4xl items-center gap-3 px-4 sm:px-6">
        <RouterLink
          :to="{ name: 'books' }"
          class="flex h-8 w-8 items-center justify-center rounded-md text-slate-500 hover:bg-slate-100 hover:text-slate-900"
          aria-label="Volver a la lista de libros"
        >
          <ArrowLeft :size="18" aria-hidden="true" />
        </RouterLink>
        <h1 class="truncate text-lg font-semibold text-slate-900">
          {{ isEdit ? (form.titulo || "Editar libro") : "Nuevo libro" }}
        </h1>
        <span v-if="dirty" class="ml-auto shrink-0 text-xs text-amber-600">Cambios sin guardar</span>
      </div>
    </nav>

    <main class="mx-auto max-w-4xl px-4 py-8 sm:px-6">
      <!-- Carga -->
      <div v-if="loading" class="space-y-4" aria-busy="true" aria-label="Cargando libro">
        <div class="h-64 animate-pulse rounded-xl border border-slate-200 bg-white"></div>
        <div class="h-48 animate-pulse rounded-xl border border-slate-200 bg-white"></div>
      </div>

      <!-- No encontrado / error de carga -->
      <div v-else-if="notFound || loadError" role="alert" class="flex flex-col items-center rounded-xl border border-slate-200 bg-white px-6 py-14 text-center">
        <CircleAlert :size="28" class="text-red-500" aria-hidden="true" />
        <p class="mt-3 font-medium text-slate-900">{{ notFound ? "Este libro no existe" : "No se pudo cargar el libro" }}</p>
        <p v-if="loadError" class="mt-1 whitespace-pre-line text-sm text-slate-600">{{ loadError }}</p>
        <AppButton variant="secondary" :icon="ArrowLeft" class="mt-5" @click="cancel">Volver a la lista</AppButton>
      </div>

      <form v-else class="space-y-8" novalidate @submit.prevent="save">
        <div
          v-if="saveError"
          ref="errorBanner"
          role="alert"
          class="flex items-start gap-2 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700 ring-1 ring-red-200"
        >
          <CircleAlert :size="18" class="mt-px shrink-0" aria-hidden="true" />
          <span class="whitespace-pre-line">{{ saveError }}</span>
        </div>

        <section class="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 class="mb-5 text-base font-semibold text-slate-900">Datos del libro</h2>
          <BookForm
            v-model="form"
            :categorias="categorias"
            :errors="errors"
            @categoria-created="onCategoriaCreated"
            @categoria-deleted="onCategoriaDeleted"
          />
        </section>

        <section>
          <div class="mb-4 flex items-end justify-between gap-4">
            <div>
              <h2 class="text-base font-semibold text-slate-900">Páginas del libro</h2>
              <p class="mt-0.5 text-sm text-slate-500">
                {{ paginas.length }} {{ paginas.length === 1 ? "página" : "páginas" }} · la numeración sigue el orden de la lista.
              </p>
            </div>
          </div>
          <p v-if="errors.paginas" class="mb-4 text-sm text-red-600">{{ errors.paginas }}</p>

          <ol class="space-y-4">
            <li v-for="(pagina, index) in paginas" :key="pagina.key" class="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div class="mb-3 flex items-center justify-between">
                <span class="text-sm font-semibold text-slate-700">Página {{ index + 1 }}</span>
                <div class="flex items-center gap-1">
                  <AppButton variant="ghost" size="sm" :icon="ArrowUp" :disabled="index === 0" :aria-label="`Subir página ${index + 1}`" title="Subir" @click="movePage(index, -1)" />
                  <AppButton variant="ghost" size="sm" :icon="ArrowDown" :disabled="index === paginas.length - 1" :aria-label="`Bajar página ${index + 1}`" title="Bajar" @click="movePage(index, 1)" />
                  <AppButton variant="ghost-danger" size="sm" :icon="Trash2" :aria-label="`Eliminar página ${index + 1}`" title="Eliminar página" @click="removePage(index)" />
                </div>
              </div>
              <RichTextEditor v-model="pagina.texto" :label="`Página ${index + 1}`" />
            </li>
          </ol>

          <button
            type="button"
            class="mt-4 flex w-full items-center justify-center gap-2 rounded-xl border-2 border-dashed border-slate-300 py-4 text-sm font-medium text-slate-600 transition hover:border-indigo-400 hover:bg-indigo-50/50 hover:text-indigo-700"
            @click="addPage"
          >
            <Plus :size="18" aria-hidden="true" /> Agregar página
          </button>
        </section>
      </form>
    </main>

    <!-- Barra de acciones -->
    <footer v-if="!loading && !notFound && !loadError" class="fixed inset-x-0 bottom-0 border-t border-slate-200 bg-white/95 backdrop-blur">
      <div class="mx-auto flex max-w-4xl items-center gap-3 px-4 py-3 sm:px-6">
        <AppButton v-if="isEdit" variant="danger" :icon="Trash2" :loading="deleting" :disabled="saving" @click="deleteBook">
          <span class="sm:hidden">Eliminar</span><span class="hidden sm:inline">Eliminar libro</span>
        </AppButton>
        <div class="ml-auto flex items-center gap-2 sm:gap-3">
          <AppButton variant="secondary" :icon="X" :disabled="saving || deleting" @click="cancel">Cancelar</AppButton>
          <AppButton :icon="Save" :loading="saving" :disabled="deleting" @click="save">Guardar</AppButton>
        </div>
      </div>
    </footer>
  </div>
</template>
