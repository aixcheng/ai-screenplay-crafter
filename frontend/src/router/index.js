import { createRouter, createWebHistory } from "vue-router";

const routes = [
  { path: "/", name: "landing", component: () => import("../views/LandingView.vue") },
  { path: "/login", name: "login", component: () => import("../views/LoginView.vue") },
  { path: "/projects", name: "projects", component: () => import("../views/ProjectsView.vue") },
  { path: "/projects/new", name: "newProject", component: () => import("../views/NewProjectView.vue") },
  { path: "/projects/:projectId/submit", name: "submitNovel", component: () => import("../views/SubmitNovelView.vue") },
  { path: "/analyze/:taskId", name: "analyze", component: () => import("../views/AnalyzeView.vue") },
  { path: "/review/:taskId", name: "review", component: () => import("../views/ReviewView.vue") },
  { path: "/screenplay/:taskId", name: "screenplay", component: () => import("../views/ScreenplayView.vue") },
  { path: "/report/:taskId", name: "report", component: () => import("../views/ReportView.vue") },
  { path: "/export/:taskId", name: "export", component: () => import("../views/ExportView.vue") },
];

export default createRouter({ history: createWebHistory(), routes });
