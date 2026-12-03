<script setup>
import { nextTick, ref } from "vue";
import { CheckCircle2, CircleSlash, Plus, Save, Trash2, X } from "@lucide/vue";

import AppButton from "./AppButton.vue";
import { categoriasApi } from "../api/client";

// Metadatos del libro. `form` se edita en sitio (v-model del padre).
const form = defineModel({ type: Object, required: true });
const props = defineProps({
  categorias: { type: Array, required: true },
  errors: { type: Object, default: () => ({}) },
});
const emit = defineEmits(["categoria-created", "categoria-deleted"]);

const inputClass =
  "block h-10 w-full rounded-lg border px-3 text-sm shadow-sm focus:outline-none focus:ring-2";
function inputStateClass(hasError) {
  return hasError
    ? `${inputClass} border-red-400 focus:border-red-500 focus:ring-red-500/30`
    : `${inputClass} border-slate-300 focus:border-indigo-500 focus:ring-indigo-500/30`;
}
function fieldClass(name) {
  return inputStateClass(!!props.errors[name]);
}

// Alta rápida de categoría sin salir del formulario.
const creatingCat = ref(false);
const catInput = ref(null);

// autofocus no aplica a elementos que aparecen después de cargar la página.
async function startCreatingCat() {
  creatingCat.value = true;
  await nextTick();
  catInput.value?.focus();
}
const newCat = ref("");
const catError = ref("");
const catLoading = ref(false);
const deletingCat = ref(false);

async function createCategoria() {
  catError.value = "";
  if (!newCat.value.trim()) {
    catError.value = "Escribe un nombre.";
    return;
  }
  catLoading.value = true;
  try {
    const cat = await categoriasApi.create({ nombre: newCat.value.trim() });
    emit("categoria-created", cat);
    form.value.categoria_id = cat.id;
    creatingCat.value = false;
    newCat.value = "";
  } catch (e) {
    catError.value = e.detail;
  } finally {
    catLoading.value = false;
  }
}

async function deleteCategoria() {
  const categoria = props.categorias.find((cat) => cat.id === form.value.categoria_id);
  if (!categoria) return;
  if (!window.confirm(`¿Eliminar la categoría "${categoria.nombre}"?`)) return;

  catError.value = "";
  deletingCat.value = true;
  try {
    await categoriasApi.remove(categoria.id);
    emit("categoria-deleted", categoria.id);
  } catch (e) {
    catError.value = e.detail;
  } finally {
    deletingCat.value = false;
  }
}
</script>

<template>
  <div class="grid gap-5 sm:grid-cols-6">
    <div class="sm:col-span-6">
      <label for="titulo" class="mb-1 block text-sm font-medium text-slate-700">Título <span class="text-red-500">*</span></label>
      <input id="titulo" v-model="form.titulo" type="text" maxlength="200" :class="fieldClass('titulo')" :aria-invalid="!!errors.titulo" />
      <p v-if="errors.titulo" class="mt-1 text-xs text-red-600">{{ errors.titulo }}</p>
    </div>

    <div class="sm:col-span-4">
      <label for="autor" class="mb-1 block text-sm font-medium text-slate-700">Autor <span class="text-red-500">*</span></label>
      <input id="autor" v-model="form.autor" type="text" maxlength="200" :class="fieldClass('autor')" :aria-invalid="!!errors.autor" />
      <p v-if="errors.autor" class="mt-1 text-xs text-red-600">{{ errors.autor }}</p>
    </div>

    <div class="sm:col-span-2">
      <label for="anio" class="mb-1 block text-sm font-medium text-slate-700">Año</label>
      <input id="anio" v-model="form.anio" type="number" min="0" max="2100" step="1" inputmode="numeric" :class="fieldClass('anio')" :aria-invalid="!!errors.anio" />
      <p v-if="errors.anio" class="mt-1 text-xs text-red-600">{{ errors.anio }}</p>
    </div>

    <div class="sm:col-span-6">
      <label for="categoria" class="mb-1 block text-sm font-medium text-slate-700">Categoría <span class="text-red-500">*</span></label>
      <div v-if="!creatingCat" class="flex gap-2">
        <select id="categoria" v-model="form.categoria_id" :class="[fieldClass('categoria_id'), 'bg-white min-w-0 flex-1']" :aria-invalid="!!errors.categoria_id">
          <option :value="null" disabled>Selecciona una categoría</option>
          <option v-for="cat in categorias" :key="cat.id" :value="cat.id">{{ cat.nombre }}</option>
        </select>
        <AppButton variant="secondary" :icon="Plus" class="shrink-0" :disabled="deletingCat" @click="startCreatingCat">Nueva</AppButton>
        <AppButton
          variant="ghost-danger"
          :icon="Trash2"
          class="shrink-0"
          :loading="deletingCat"
          :disabled="!form.categoria_id || catLoading"
          aria-label="Eliminar categoría seleccionada"
          title="Eliminar categoría seleccionada"
          @click="deleteCategoria"
        >Eliminar</AppButton>
      </div>
      <div v-else class="flex gap-2">
        <input
          ref="catInput"
          v-model="newCat"
          type="text"
          maxlength="100"
          placeholder="Nombre de la nueva categoría"
          aria-label="Nombre de la nueva categoría"
          :class="inputStateClass(!!catError)"
          @keydown.enter.prevent="createCategoria"
        />
        <AppButton :icon="Save" :loading="catLoading" :disabled="deletingCat" class="shrink-0" @click="createCategoria">Crear</AppButton>
        <AppButton variant="ghost" :icon="X" class="shrink-0" aria-label="Cancelar nueva categoría" @click="creatingCat = false; catError = ''" />
      </div>
      <p v-if="catError" class="mt-1 text-xs text-red-600">{{ catError }}</p>
      <p v-else-if="errors.categoria_id" class="mt-1 text-xs text-red-600">{{ errors.categoria_id }}</p>
    </div>

    <div class="sm:col-span-6">
      <label for="descripcion" class="mb-1 block text-sm font-medium text-slate-700">Descripción</label>
      <textarea
        id="descripcion"
        v-model="form.descripcion"
        rows="3"
        maxlength="2000"
        class="block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
      ></textarea>
    </div>

    <div class="sm:col-span-4">
      <label for="portada" class="mb-1 block text-sm font-medium text-slate-700">URL de portada</label>
      <input id="portada" v-model="form.portada_url" type="url" maxlength="500" placeholder="https://…" :class="fieldClass('portada_url')" :aria-invalid="!!errors.portada_url" />
      <p v-if="errors.portada_url" class="mt-1 text-xs text-red-600">{{ errors.portada_url }}</p>
    </div>

    <div class="sm:col-span-2">
      <span id="estado-label" class="mb-1 block text-sm font-medium text-slate-700">Estado</span>
      <button
        type="button"
        role="switch"
        :aria-checked="form.estado === 1"
        aria-labelledby="estado-label"
        class="flex h-10 w-full items-center gap-3 rounded-lg border border-slate-300 bg-white px-3 text-sm shadow-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500/30"
        @click="form.estado = form.estado === 1 ? 0 : 1"
      >
        <span class="relative inline-flex h-5 w-9 shrink-0 rounded-full transition-colors" :class="form.estado === 1 ? 'bg-emerald-500' : 'bg-slate-300'">
          <span class="absolute top-0.5 h-4 w-4 rounded-full bg-white shadow transition-all" :class="form.estado === 1 ? 'left-[18px]' : 'left-0.5'"></span>
        </span>
        <span v-if="form.estado === 1" class="inline-flex items-center gap-1 font-medium text-emerald-700">
          <CheckCircle2 :size="16" aria-hidden="true" /> Activo
        </span>
        <span v-else class="inline-flex items-center gap-1 font-medium text-slate-600">
          <CircleSlash :size="16" aria-hidden="true" /> Inactivo
        </span>
      </button>
    </div>
  </div>
</template>
