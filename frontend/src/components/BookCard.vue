<script setup>
import { CheckCircle2, CircleSlash } from "@lucide/vue";

defineProps({ libro: { type: Object, required: true } });
</script>

<template>
  <RouterLink
    :to="{ name: 'book-edit', params: { id: libro.id } }"
    class="group flex flex-col rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition
           hover:border-indigo-300 hover:shadow-md focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
  >
    <div class="flex items-start justify-between gap-3">
      <h2 class="text-base font-semibold leading-snug text-slate-900 group-hover:text-indigo-700">
        {{ libro.titulo }}
      </h2>
      <span
        v-if="libro.estado === 1"
        class="inline-flex shrink-0 items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-700 ring-1 ring-emerald-200"
      >
        <CheckCircle2 :size="14" aria-hidden="true" /> Activo
      </span>
      <span
        v-else
        class="inline-flex shrink-0 items-center gap-1 rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600 ring-1 ring-slate-200"
      >
        <CircleSlash :size="14" aria-hidden="true" /> Inactivo
      </span>
    </div>
    <p class="mt-1 text-sm text-slate-600">{{ libro.autor }}</p>
    <div class="mt-4 flex items-center gap-2 text-xs text-slate-500">
      <span class="rounded-md bg-slate-100 px-2 py-0.5 font-medium text-slate-600">{{ libro.categoria_nombre }}</span>
      <span v-if="libro.anio !== null">{{ libro.anio }}</span>
    </div>
  </RouterLink>
</template>
