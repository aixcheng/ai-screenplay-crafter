<template>
  <div class="page-container" style="max-width: 700px; margin: 0 auto; padding: 32px 24px">
    <h2 style="color: #fff; margin-bottom: 24px">📝 新建剧本项目</h2>

    <el-card style="background: #1a1a2e; border: 1px solid #2a2a3e">
      <el-form label-position="top">
        <el-form-item label="项目名称">
          <el-input v-model="name" placeholder="如：改编《红楼梦》第三回" size="large" />
        </el-form-item>
        <el-form-item label="备注（可选）">
          <el-input v-model="notes" type="textarea" :rows="2"
                    placeholder="如：保留宝黛初见的情感层次，重点改编对话部分" />
        </el-form-item>
        <el-form-item label="上传小说文本">
          <el-input v-model="novelText" type="textarea" :rows="12"
                    placeholder="粘贴小说文本（至少3章）...&#10;&#10;第一章 标题&#10;正文内容...&#10;&#10;第二章 标题&#10;正文内容..." />
        </el-form-item>
        <el-form-item label="章节数">
          <el-input-number v-model="chapterCount" :min="1" :max="50" size="small" />
          <span style="margin-left: 8px; color: #888; font-size: 12px">用于预填项目信息，实际以文本中的章节标记为准</span>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" size="large" @click="handleCreate" :loading="creating" style="width: 100%">
            开始创作
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <p v-if="error" style="color: #e94560; margin-top: 12px; text-align: center">{{ error }}</p>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import { useTaskStore } from "../stores/task";
import axios from "axios";
import { ElMessage } from "element-plus";

const router = useRouter();
const auth = useAuthStore();
const taskStore = useTaskStore();

const name = ref("");
const notes = ref("");
const novelText = ref("");
const chapterCount = ref(3);
const creating = ref(false);
const error = ref("");

async function handleCreate() {
  error.value = "";

  if (!name.value.trim()) {
    error.value = "请填写项目名称";
    return;
  }
  if (!novelText.value.trim()) {
    error.value = "请粘贴小说文本";
    return;
  }

  creating.value = true;
  try {
    // 1. 创建项目
    const projResp = await axios.post("/api/projects", {
      name: name.value.trim(),
      notes: notes.value.trim(),
      chapter_count: chapterCount.value,
    }, { headers: auth.getAuthHeader() });

    const project = projResp.data.project;

    // 2. 提交小说，启动 Pipeline
    const analyzeResp = await axios.post("/api/analyze", {
      title: name.value.trim(),
      content: novelText.value,
      chapter_count: chapterCount.value,
    });

    const taskId = analyzeResp.data.id;
    taskStore.setTaskId(taskId);

    // 3. 关联 task 到 project
    await axios.put(`/api/projects/${project.id}`, {
      task_id: taskId,
      status: "in_progress",
    }, { headers: auth.getAuthHeader() });

    ElMessage.success("项目已创建，开始分析");
    router.push(`/analyze/${taskId}`);
  } catch (e) {
    error.value = e.response?.data?.error || "创建失败，请重试";
  } finally {
    creating.value = false;
  }
}
</script>
