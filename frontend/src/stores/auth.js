import { defineStore } from "pinia";
import { computed, ref } from "vue";

// Token en localStorage (aceptable para un proyecto escolar; en producción
// se usaría una cookie httpOnly + SameSite). Nunca se escribe en consola.
const STORAGE_KEY = "bv_auth";

function loadSession() {
  try {
    const data = JSON.parse(localStorage.getItem(STORAGE_KEY));
    if (data?.token && data?.expiresAt > Date.now()) return data;
  } catch {
    /* valor corrupto: se ignora */
  }
  localStorage.removeItem(STORAGE_KEY);
  return null;
}

export const useAuthStore = defineStore("auth", () => {
  const session = ref(loadSession());

  const token = computed(() => session.value?.token ?? null);
  const username = computed(() => session.value?.username ?? "");
  // Se revisa la expiración en cada acceso: un token vencido cuenta como sin sesión.
  const isAuthenticated = computed(
    () => !!session.value && session.value.expiresAt > Date.now(),
  );

  function setSession({ access_token, expires_in }, user) {
    session.value = {
      token: access_token,
      username: user,
      expiresAt: Date.now() + expires_in * 1000,
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(session.value));
  }

  function logout() {
    session.value = null;
    localStorage.removeItem(STORAGE_KEY);
  }

  return { token, username, isAuthenticated, setSession, logout };
});
