import { createRouter, createWebHistory } from "vue-router";

const routes = [
  { path: "/", name: "home", component: () => import("../views/HomeView.vue") },
  { path: "/analyze/:taskId", name: "analyze", component: () => import("../views/AnalyzeView.vue") },
  { path: "/review/:taskId", name: "review", component: () => import("../views/ReviewView.vue") },
  { path: "/screenplay/:taskId", name: "screenplay", component: () => import("../views/ScreenplayView.vue") },
  { path: "/report/:taskId", name: "report", component: () => import("../views/ReportView.vue") },
  { path: "/export/:taskId", name: "export", component: () => import("../views/ExportView.vue") },
  // KG 可视化暂时禁用（质量重构阶段）
  // { path: "/kg/:taskId", name: "kg", component: () => import("../views/KnowledgeGraph.vue") },
];

export default createRouter({ history: createWebHistory(), routes });
