<template>
  <div class="page-container" style="max-width: 900px; margin: 0 auto; padding: 32px 24px">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px">
      <h2 style="color: #fff; margin: 0">📁 我的剧本</h2>
      <div style="display: flex; gap: 12px; align-items: center">
        <el-dropdown @command="handleCommand" trigger="click">
          <span style="color: #ccc; cursor: pointer; font-size: 14px">
            👤 {{ auth.username }}
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="home">🏠 返回首页</el-dropdown-item>
              <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <el-button type="primary" @click="router.push('/projects/new')">+ 新建项目</el-button>
      </div>
    </div>

    <!-- 项目列表 -->
    <div v-if="projects.length > 0">
      <el-card v-for="p in projects" :key="p.id" shadow="hover" class="project-card"
               :body-style="{ padding: '20px 24px' }">
        <div style="display: flex; justify-content: space-between; align-items: flex-start">
          <div style="flex: 1">
            <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 8px">
              <h3 style="margin: 0; color: #fff">{{ p.name }}</h3>
              <el-tag v-if="p.status === 'completed'" type="success" size="small">已完成</el-tag>
              <el-tag v-else-if="p.status === 'in_progress'" type="warning" size="small">进行中</el-tag>
              <el-tag v-else type="info" size="small">草稿</el-tag>
            </div>
            <p v-if="p.notes" style="color: #888; font-size: 13px; margin-bottom: 6px">{{ p.notes }}</p>
            <p style="color: #666; font-size: 12px; margin: 0">
              {{ formatDate(p.created_at) }}
              <span v-if="p.chapter_count">· {{ p.chapter_count }}章</span>
            </p>
          </div>
          <div style="display: flex; gap: 8px; align-items: center">
            <!-- 已完成：查看剧本 -->
            <el-button v-if="p.status === 'completed' && p.task_id"
                       type="success" size="small" @click="viewScreenplay(p)">
              查看剧本
            </el-button>
            <!-- 进行中：继续创作 -->
            <el-button v-else-if="p.task_id"
                       type="primary" size="small" @click="continueProject(p)">
              继续创作
            </el-button>
            <!-- 草稿：开始创作（去提交小说） -->
            <el-button v-else
                       type="primary" size="small" @click="startProject(p)">
              开始创作
            </el-button>
            <el-button size="small" text type="danger" @click="deleteProject(p)">删除</el-button>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 空状态 -->
    <div v-else class="empty">
      <p style="font-size: 48px; margin-bottom: 16px">📝</p>
      <p style="color: #888">还没有项目，点击上方按钮开始创作</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import { useTaskStore } from "../stores/task";
import axios from "axios";
import { ElMessage, ElMessageBox } from "element-plus";

const router = useRouter();
const auth = useAuthStore();
const taskStore = useTaskStore();

const projects = ref([]);

async function loadProjects() {
  try {
    const { data } = await axios.get("/api/projects", { headers: auth.getAuthHeader() });
    projects.value = data.projects || [];
  } catch (e) {
    if (e.response?.status === 401) {
      auth.logout();
      router.push("/login");
    }
  }
}

function startProject(p) {
  router.push(`/projects/${p.id}/submit`);
}

function continueProject(p) {
  taskStore.setTaskId(p.task_id);
  router.push(`/analyze/${p.task_id}`);
}

function viewScreenplay(p) {
  taskStore.setTaskId(p.task_id);
  router.push(`/analyze/${p.task_id}`);
}

async function deleteProject(p) {
  try {
    await ElMessageBox.confirm(`确定删除项目「${p.name}」？`, "确认删除", { type: "warning" });
    await axios.delete(`/api/projects/${p.id}`, { headers: auth.getAuthHeader() });
    ElMessage.success("已删除");
    loadProjects();
  } catch (e) { /* 取消 */ }
}

function handleCommand(cmd) {
  if (cmd === "home") {
    router.push("/");
  } else if (cmd === "logout") {
    auth.logout();
    router.push("/");
  }
}

function formatDate(s) {
  if (!s) return "";
  return s.split("T")[0];
}

onMounted(() => {
  if (!auth.isLoggedIn) {
    router.push("/login");
    return;
  }
  loadProjects();
});
</script>

<style scoped>
.project-card { margin-bottom: 12px; background: #1a1a2e; border: 1px solid #2a2a3e; }
.project-card:hover { border-color: #e94560; }
.empty { text-align: center; padding: 80px 24px; }
</style>
