<template>
  <div class="login-page">
    <div class="login-card">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px">
        <h2 class="login-title" style="margin: 0">AI 剧本制作家</h2>
        <el-button text size="small" @click="router.push('/')" style="color: #888">✕ 返回首页</el-button>
      </div>

      <el-tabs v-model="activeTab" class="login-tabs">
        <el-tab-pane label="登录" name="login" />
        <el-tab-pane label="注册" name="register" />
      </el-tabs>

      <el-form @submit.prevent="handleSubmit" class="login-form">
        <el-form-item>
          <el-input v-model="username" placeholder="用户名" size="large" />
        </el-form-item>
        <el-form-item>
          <el-input v-model="password" type="password" placeholder="密码" size="large" show-password />
        </el-form-item>
        <el-form-item v-if="activeTab === 'register'">
          <el-input v-model="confirmPassword" type="password" placeholder="确认密码" size="large" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" size="large" @click="handleSubmit" :loading="loading" style="width: 100%">
            {{ activeTab === 'login' ? '登录' : '注册' }}
          </el-button>
        </el-form-item>
      </el-form>

      <p class="login-error" v-if="error">{{ error }}</p>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import { ElMessage } from "element-plus";

const router = useRouter();
const auth = useAuthStore();

const activeTab = ref("login");
const username = ref("");
const password = ref("");
const confirmPassword = ref("");
const loading = ref(false);
const error = ref("");

async function handleSubmit() {
  error.value = "";
  if (!username.value.trim() || !password.value.trim()) {
    error.value = "请填写用户名和密码";
    return;
  }

  if (activeTab.value === "register") {
    if (password.value !== confirmPassword.value) {
      error.value = "两次密码不一致";
      return;
    }
    if (password.value.length < 4) {
      error.value = "密码至少4个字符";
      return;
    }
  }

  loading.value = true;
  try {
    if (activeTab.value === "login") {
      await auth.login(username.value.trim(), password.value);
    } else {
      await auth.register(username.value.trim(), password.value);
    }
    ElMessage.success(activeTab.value === "login" ? "登录成功" : "注册成功");
    router.push("/projects");
  } catch (e) {
    error.value = e.response?.data?.error || "操作失败，请重试";
  } finally {
    loading.value = false;
  }
}
</script>

<style scoped>
.login-page { min-height: 100vh; display: flex; align-items: center; justify-content: center; background: #0f0f1a; }
.login-card { width: 400px; padding: 40px; background: #1a1a2e; border-radius: 12px; border: 1px solid #2a2a3e; }
.login-title { font-size: 20px; color: #fff; }
.login-tabs { margin-bottom: 8px; }
.login-error { color: #e94560; text-align: center; font-size: 13px; margin-top: 8px; }
</style>
