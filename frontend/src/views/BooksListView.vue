<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { BookOpen, CircleAlert, LogOut, Plus, RefreshCw } from "@lucide/vue";

import AppButton from "../components/AppButton.vue";
import BookCard from "../components/BookCard.vue";
import { librosApi } from "../api/client";
import { useAuthStore } from "../stores/auth";

const router = useRouter();
const auth = useAuthStore();

const libros = ref([]);
const loading = ref(true);
const error = ref("");

async function load() {
  loading.value = true;
  error.value = "";
  try {
    libros.value = await librosApi.list();
  } catch (e) {
    error.value = e.detail;
  } finally {
    loading.value = false;
  }
}

function logout() {
  auth.logout();
  router.replace({ name: "login" });
}

onMounted(load);
</script>

<template>
  <div class="min-h-screen">
    <nav class="border-b border-slate-200 bg-white">
      <div class="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 sm:px-6">
        <div class="flex items-center gap-2 font-semibold text-slate-900">
          <BookOpen :size="20" class="text-indigo-600" aria-hidden="true" />
          Biblioteca Virtual
        </div>
        <div class="flex items-center gap-2">
          <span class="hidden text-sm text-slate-500 sm:inline">{{ auth.username }}</span>
          <AppButton variant="ghost" size="sm" :icon="LogOut" @click="logout">Cerrar sesión</AppButton>
        </div>
      </div>
    </nav>

    <main class="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <header class="mb-6 flex items-center justify-between gap-4">
        <div>
          <h1 class="text-2xl font-semibold text-slate-900">Libros</h1>
          <p v-if="!loading && !error" class="mt-1 text-sm text-slate-500">
            {{ libros.length }} {{ libros.length === 1 ? "libro" : "libros" }}
          </p>
        </div>
        <AppButton size="lg" :icon="Plus" @click="router.push({ name: 'book-new' })">Nuevo libro</AppButton>
      </header>

      <!-- Carga -->
      <div v-if="loading" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" aria-busy="true" aria-label="Cargando libros">
        <div v-for="n in 6" :key="n" class="h-32 animate-pulse rounded-xl border border-slate-200 bg-white p-5">
          <div class="h-4 w-2/3 rounded bg-slate-200"></div>
          <div class="mt-3 h-3 w-1/3 rounded bg-slate-100"></div>
          <div class="mt-8 h-3 w-1/4 rounded bg-slate-100"></div>
        </div>
      </div>

      <!-- Error -->
      <div
        v-else-if="error"
        role="alert"
        class="flex flex-col items-center rounded-xl border border-red-200 bg-red-50 px-6 py-10 text-center"
      >
        <CircleAlert :size="28" class="text-red-500" aria-hidden="true" />
        <p class="mt-3 text-sm font-medium text-red-800">No se pudieron cargar los libros</p>
        <p class="mt-1 whitespace-pre-line text-sm text-red-700">{{ error }}</p>
        <AppButton variant="secondary" size="sm" :icon="RefreshCw" class="mt-4" @click="load">Reintentar</AppButton>
      </div>

      <!-- Vacío -->
      <div
        v-else-if="libros.length === 0"
        class="flex flex-col items-center rounded-xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center"
      >
        <BookOpen :size="32" class="text-slate-400" aria-hidden="true" />
        <p class="mt-3 font-medium text-slate-900">No hay libros todavía</p>
        <p class="mt-1 text-sm text-slate-500">Crea el primero para que aparezca en la biblioteca.</p>
        <AppButton :icon="Plus" class="mt-5" @click="router.push({ name: 'book-new' })">Nuevo libro</AppButton>
      </div>

      <!-- Lista -->
      <div v-else class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <BookCard v-for="libro in libros" :key="libro.id" :libro="libro" />
      </div>
    </main>
  </div>
</template>
