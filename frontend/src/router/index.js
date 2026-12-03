import { createRouter, createWebHistory } from "vue-router";
import { useAuthStore } from "../stores/auth";

const routes = [
  {
    path: "/login",
    name: "login",
    component: () => import("../views/LoginView.vue"),
    meta: { public: true },
  },
  { path: "/", name: "books", component: () => import("../views/BooksListView.vue") },
  { path: "/libros/nuevo", name: "book-new", component: () => import("../views/BookEditView.vue") },
  {
    path: String.raw`/libros/:id(\d+)`,
    name: "book-edit",
    component: () => import("../views/BookEditView.vue"),
    props: true,
  },
  { path: "/:pathMatch(.*)*", redirect: "/" },
];

const router = createRouter({ history: createWebHistory(), routes });

router.beforeEach((to) => {
  const auth = useAuthStore();
  if (!to.meta.public && !auth.isAuthenticated) {
    auth.logout(); // limpia un token vencido que siguiera en localStorage
    return { name: "login", query: to.fullPath !== "/" ? { redirect: to.fullPath } : {} };
  }
  if (to.name === "login" && auth.isAuthenticated) return { name: "books" };
});

export default router;
