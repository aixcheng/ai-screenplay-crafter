<template>
  <div class="page-container" style="max-width: 700px; margin: 0 auto; padding: 32px 24px">
    <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 24px">
      <el-button text size="small" @click="router.push('/projects')">← 返回</el-button>
      <h2 style="color: #fff; margin: 0">📖 提交小说文本</h2>
    </div>

    <el-card style="background: #1a1a2e; border: 1px solid #2a2a3e; margin-bottom: 16px">
      <el-form label-position="top">
        <el-form-item>
          <el-radio-group v-model="inputMode" size="small" style="margin-bottom: 12px">
            <el-radio-button value="paste">粘贴文本</el-radio-button>
            <el-radio-button value="upload">上传文件</el-radio-button>
          </el-radio-group>
        </el-form-item>

        <!-- 粘贴模式 -->
        <el-form-item v-if="inputMode === 'paste'" label="小说文本（至少3章）">
          <el-input v-model="novelText" type="textarea" :rows="16"
                    placeholder="第一章 标题&#10;正文内容...&#10;&#10;第二章 标题&#10;正文内容...&#10;&#10;第三章 标题&#10;正文内容..." />
        </el-form-item>

        <!-- 上传模式 -->
        <el-form-item v-else label="选择文本文件">
          <el-upload
            :auto-upload="false"
            :on-change="handleFileChange"
            :limit="1"
            accept=".txt"
            drag
          >
            <div style="padding: 20px">
              <p style="font-size: 32px; margin-bottom: 8px">📂</p>
              <p>将 .txt 文件拖到此处，或点击选择</p>
              <p style="color: #888; font-size: 12px">支持 UTF-8 编码的文本文件</p>
            </div>
          </el-upload>
          <p v-if="fileName" style="color: #67C23A; margin-top: 8px; font-size: 13px">
            已选择：{{ fileName }}
          </p>
        </el-form-item>

        <el-form-item label="章节数">
          <el-input-number v-model="chapterCount" :min="1" :max="50" size="small" />
          <span style="margin-left: 8px; color: #888; font-size: 12px">预估值，实际以文本内容为准</span>
        </el-form-item>
      </el-form>
    </el-card>

    <el-button type="primary" size="large" @click="handleSubmit" :loading="submitting" style="width: 100%">
      🚀 开始创作
    </el-button>

    <p v-if="error" style="color: #e94560; margin-top: 12px; text-align: center">{{ error }}</p>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useAuthStore } from "../stores/auth";
import { useTaskStore } from "../stores/task";
import axios from "axios";
import { ElMessage } from "element-plus";

const router = useRouter();
const route = useRoute();
const auth = useAuthStore();
const taskStore = useTaskStore();

const projectId = route.params.projectId;

const inputMode = ref("paste");
const novelText = ref("");
const fileName = ref("");
const fileContent = ref("");
const chapterCount = ref(3);
const submitting = ref(false);
const error = ref("");

function handleFileChange(file) {
  fileName.value = file.name;
  const reader = new FileReader();
  reader.onload = (e) => {
    fileContent.value = e.target.result;
  };
  reader.onerror = () => {
    error.value = "文件读取失败";
  };
  reader.readAsText(file.raw, "UTF-8");
}

async function handleSubmit() {
  error.value = "";

  const content = inputMode.value === "paste" ? novelText.value : fileContent.value;
  if (!content.trim()) {
    error.value = inputMode.value === "paste" ? "请粘贴小说文本" : "请选择文件";
    return;
  }

  submitting.value = true;
  try {
    // 提交小说，启动 Pipeline
    const { data } = await axios.post("/api/analyze", {
      title: "未命名",
      content: content,
      chapter_count: chapterCount.value,
    });

    const taskId = data.id;
    taskStore.setTaskId(taskId);

    // 关联 task 到 project
    await axios.put(`/api/projects/${projectId}`, {
      task_id: taskId,
      status: "in_progress",
    }, { headers: auth.getAuthHeader() });

    ElMessage.success("开始分析");
    router.push(`/analyze/${taskId}`);
  } catch (e) {
    error.value = e.response?.data?.error || "提交失败";
  } finally {
    submitting.value = false;
  }
}
</script>
