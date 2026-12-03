<script setup>
import { ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { BookOpen, CircleAlert, LogIn } from "@lucide/vue";

import AppButton from "../components/AppButton.vue";
import { authApi } from "../api/client";
import { useAuthStore } from "../stores/auth";

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();

const username = ref("");
const password = ref("");
const loading = ref(false);
const error = ref(route.query.expired ? "Tu sesión expiró. Inicia sesión de nuevo." : "");

// Solo se aceptan rutas internas para evitar redirecciones abiertas.
function safeRedirect(value) {
  return typeof value === "string" && value.startsWith("/") && !value.startsWith("//") ? value : "/";
}

async function submit() {
  error.value = "";
  if (!username.value.trim() || !password.value) {
    error.value = "Escribe tu usuario y contraseña.";
    return;
  }
  loading.value = true;
  try {
    const data = await authApi.login(username.value.trim(), password.value);
    auth.setSession(data, username.value.trim());
    router.replace(safeRedirect(route.query.redirect));
  } catch (e) {
    error.value = e.status === 401 ? "Credenciales inválidas." : e.detail;
    password.value = "";
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <main class="flex min-h-screen items-center justify-center px-4">
    <div class="w-full max-w-sm">
      <div class="mb-8 flex flex-col items-center text-center">
        <div class="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm">
          <BookOpen :size="26" aria-hidden="true" />
        </div>
        <h1 class="text-2xl font-semibold text-slate-900">Biblioteca Virtual</h1>
        <p class="mt-1 text-sm text-slate-500">Panel de administración</p>
      </div>

      <form class="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm" novalidate @submit.prevent="submit">
        <div
          v-if="error"
          role="alert"
          class="flex items-start gap-2 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700 ring-1 ring-red-200"
        >
          <CircleAlert :size="18" class="mt-px shrink-0" aria-hidden="true" />
          <span>{{ error }}</span>
        </div>

        <div>
          <label for="username" class="mb-1 block text-sm font-medium text-slate-700">Usuario</label>
          <input
            id="username"
            v-model="username"
            type="text"
            autocomplete="username"
            autofocus
            class="block h-10 w-full rounded-lg border border-slate-300 px-3 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
          />
        </div>
        <div>
          <label for="password" class="mb-1 block text-sm font-medium text-slate-700">Contraseña</label>
          <input
            id="password"
            v-model="password"
            type="password"
            autocomplete="current-password"
            class="block h-10 w-full rounded-lg border border-slate-300 px-3 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
          />
        </div>

        <AppButton type="submit" :icon="LogIn" :loading="loading" class="w-full">Iniciar sesión</AppButton>
      </form>
    </div>
  </main>
</template>
