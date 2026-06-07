import { createRouter, createWebHistory } from "vue-router";

const routes = [
  { path: "/", name: "landing", component: () => import("../views/LandingView.vue") },
  { path: "/login", name: "login", component: () => import("../views/LoginView.vue") },
  { path: "/projects", name: "projects", component: () => import("../views/ProjectsView.vue"), meta: { requiresAuth: true } },
  { path: "/projects/new", name: "newProject", component: () => import("../views/NewProjectView.vue"), meta: { requiresAuth: true } },
  { path: "/projects/:projectId/submit", name: "submitNovel", component: () => import("../views/SubmitNovelView.vue"), meta: { requiresAuth: true } },
  { path: "/analyze/:taskId", name: "analyze", component: () => import("../views/AnalyzeView.vue"), meta: { requiresAuth: true } },
  { path: "/review/:taskId", name: "review", component: () => import("../views/ReviewView.vue"), meta: { requiresAuth: true } },
  { path: "/screenplay/:taskId", name: "screenplay", component: () => import("../views/ScreenplayView.vue"), meta: { requiresAuth: true } },
  { path: "/report/:taskId", name: "report", component: () => import("../views/ReportView.vue"), meta: { requiresAuth: true } },
  { path: "/export/:taskId", name: "export", component: () => import("../views/ExportView.vue"), meta: { requiresAuth: true } },
];

const router = createRouter({ history: createWebHistory(), routes });

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem("token");
  if (to.meta.requiresAuth && !token) {
    next("/login");
  } else {
    next();
  }
});

export default router;
