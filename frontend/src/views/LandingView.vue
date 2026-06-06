<template>
  <div class="landing">
    <!-- 顶部导航 -->
    <nav class="top-nav">
      <span class="nav-brand" @click="router.push('/')">🎬 AI 剧本制作家</span>
      <div class="nav-actions">
        <template v-if="auth.isLoggedIn">
          <el-dropdown @command="handleCommand" trigger="click">
            <span class="nav-user">
              👤 {{ auth.username }}
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="projects">📁 我的剧本</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>
        <template v-else>
          <el-button text size="small" style="color: #ccc" @click="router.push('/login')">登录</el-button>
          <el-button size="small" type="primary" @click="router.push('/login')">注册</el-button>
        </template>
      </div>
    </nav>

    <!-- Hero -->
    <section class="hero">
      <h1 class="hero-title">AI 剧本制作家</h1>
      <p class="hero-subtitle">将小说转化为专业剧本的 AI 辅助创作工具</p>
      <p class="hero-desc">6 个 AI Agent 协作 · 三阶段 Pipeline · 分批预览编辑 · 知识图谱校验</p>
      <div class="hero-actions">
        <el-button type="primary" size="large" round @click="startCreate">🚀 马上创作</el-button>
        <el-button size="large" round @click="scrollToFeatures">了解更多</el-button>
      </div>
    </section>

    <!-- 功能卡片 -->
    <section class="features" id="features">
      <h2 class="section-title">核心功能</h2>
      <div class="feature-grid">
        <div class="feature-card">
          <div class="feature-icon">🎭</div>
          <h3>智能剧本生成</h3>
          <p>上传 3 章以上小说，AI 自动识别人物关系、拆解场景、追踪角色弧光，生成符合行业规范的结构化剧本</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon">📝</div>
          <h3>分批预览编辑</h3>
          <p>逐批生成剧本场景，支持直接编辑对白和动作文本、调整时间线顺序、插入场景转换描述</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon">🔍</div>
          <h3>质量评估报告</h3>
          <p>7 维度自动化评分——连贯性、冲突密度、对白自然度、空间合理性、弧光完整性、对话饱满度、原文利用率</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon">📁</div>
          <h3>项目管理</h3>
          <p>创建多个剧本项目，记录创作历史。随时继续未完成的作品或回顾已完成的剧本</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon">🎬</div>
          <h3>空间调度</h3>
          <p>自动为每场戏注入角色站位、朝向、高低位和道具位置，输出可直接用于排演的剧本</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon">📥</div>
          <h3>一键导出</h3>
          <p>完成创作后导出标准 YAML 剧本文件和 JSON 评估报告，浏览器直接下载</p>
        </div>
      </div>
    </section>

    <!-- 工作流程 -->
    <section class="workflow">
      <h2 class="section-title">创作流程</h2>
      <el-steps :active="4" align-center>
        <el-step title="新建项目" description="填写项目信息和备注" />
        <el-step title="提交小说" description="上传或粘贴小说文本" />
        <el-step title="分批审阅" description="逐批预览、编辑对白" />
        <el-step title="导出剧本" description="下载 YAML 剧本文件" />
      </el-steps>
    </section>

    <!-- 底部 -->
    <footer class="landing-footer">
      <p>AI 剧本制作家 · 小说到剧本的一站式创作平台</p>
    </footer>
  </div>
</template>

<script setup>
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import { ArrowDown } from "@element-plus/icons-vue";

const router = useRouter();
const auth = useAuthStore();

function startCreate() {
  if (auth.isLoggedIn) {
    router.push("/projects");
  } else {
    router.push("/login");
  }
}

function scrollToFeatures() {
  document.getElementById("features")?.scrollIntoView({ behavior: "smooth" });
}

function handleCommand(cmd) {
  if (cmd === "projects") {
    router.push("/projects");
  } else if (cmd === "logout") {
    auth.logout();
    router.push("/");
  }
}
</script>

<style scoped>
.landing { min-height: 100vh; background: linear-gradient(180deg, #0f0f1a 0%, #1a1a2e 50%, #0f0f1a 100%); color: #e0e0e0; }

/* 顶部导航 */
.top-nav { display: flex; justify-content: space-between; align-items: center; padding: 16px 32px; border-bottom: 1px solid #1a1a2e; }
.nav-brand { font-size: 16px; font-weight: 700; color: #fff; cursor: pointer; }
.nav-actions { display: flex; align-items: center; gap: 8px; }
.nav-user { color: #ccc; cursor: pointer; display: flex; align-items: center; gap: 4px; font-size: 14px; }
.nav-user:hover { color: #fff; }

.hero { text-align: center; padding: 80px 24px 60px; }
.hero-title { font-size: 52px; font-weight: 800; margin-bottom: 16px; background: linear-gradient(135deg, #e94560, #ff6b6b); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.hero-subtitle { font-size: 22px; color: #ccc; margin-bottom: 8px; }
.hero-desc { font-size: 15px; color: #888; margin-bottom: 32px; }
.hero-actions { display: flex; gap: 16px; justify-content: center; }

.features { padding: 60px 24px; max-width: 1200px; margin: 0 auto; }
.section-title { text-align: center; font-size: 32px; margin-bottom: 40px; color: #fff; }
.feature-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 24px; }
.feature-card { background: #1a1a2e; border: 1px solid #2a2a3e; border-radius: 12px; padding: 32px 24px; transition: transform 0.2s, border-color 0.2s; }
.feature-card:hover { transform: translateY(-4px); border-color: #e94560; }
.feature-icon { font-size: 36px; margin-bottom: 16px; }
.feature-card h3 { font-size: 18px; margin-bottom: 8px; color: #fff; }
.feature-card p { font-size: 14px; color: #888; line-height: 1.7; }

.workflow { padding: 60px 24px; max-width: 900px; margin: 0 auto; }
.workflow :deep(.el-step__title) { color: #ccc; }
.workflow :deep(.el-step__description) { color: #888; }

.landing-footer { text-align: center; padding: 40px; color: #666; font-size: 13px; border-top: 1px solid #1a1a2e; }
</style>
