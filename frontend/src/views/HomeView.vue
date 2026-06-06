<template>
  <div class="page-container">
    <div class="home-hero">
      <h1 class="home-title">AI 剧本制作家</h1>
      <p class="home-subtitle">将你的小说转化为专业结构化剧本</p>
      <div class="feature-tags">
        <el-tag type="danger" effect="dark">6 Agent 协作</el-tag>
        <!-- KG 可视化暂时禁用（质量重构阶段）
        <el-tag type="warning" effect="dark">知识图谱</el-tag>
        -->
        <el-tag type="success" effect="dark">空间调度</el-tag>
        <el-tag effect="dark">5 维评分</el-tag>
      </div>
    </div>

    <el-card class="upload-card" shadow="hover">
      <template #header>
        <span class="card-header-text">📖 上传小说</span>
      </template>

      <el-form :model="form" label-position="top" @submit.prevent="handleSubmit">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="作品标题">
              <el-input v-model="form.title" placeholder="输入小说名称（可选）" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="改编章节数">
              <el-input-number v-model="form.chapterCount" :min="1" :max="50" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="小说正文">
          <el-input
            v-model="form.content"
            type="textarea"
            :rows="16"
            placeholder="将小说文本粘贴到此处，或点击下方按钮上传 .txt 文件..."
            :class="{ 'is-invalid': contentError }"
          />
          <div class="upload-actions">
            <el-upload
              :auto-upload="false"
              :show-file-list="false"
              accept=".txt"
              @change="handleFileUpload"
            >
              <el-button type="default" :icon="UploadIcon">
                上传 .txt 文件
              </el-button>
            </el-upload>
            <span class="char-count" :class="{ 'over-limit': charCount > 100000 }">
              {{ charCount.toLocaleString() }} / 100,000 字
            </span>
          </div>
          <div v-if="contentError" class="error-text">{{ contentError }}</div>
        </el-form-item>

        <el-form-item>
          <el-button
            type="danger"
            size="large"
            :loading="submitting"
            :disabled="!canSubmit"
            @click="handleSubmit"
            style="width: 100%"
          >
            {{ submitting ? '正在创建任务...' : '开始转换 🎬' }}
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <div class="how-it-works">
      <h2>转换流程</h2>
      <el-steps :active="0" align-center>
        <el-step title="上传小说" description="粘贴或上传文本" />
        <el-step title="AI 分析" description="6 Agent 协作拆解" />
        <el-step title="确认元数据" description="预览修正角色场景" />
        <el-step title="生成剧本" description="YAML + 空间调度" />
        <el-step title="导出" description="下载剧本文件" />
      </el-steps>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue';
import { useRouter } from 'vue-router';
import { useTaskStore } from '../stores/task';
import { Upload as UploadIcon } from '@element-plus/icons-vue';

const router = useRouter();
const taskStore = useTaskStore();

const form = ref({
  title: '',
  content: '',
  chapterCount: 3,
});
const submitting = ref(false);
const contentError = ref('');

const charCount = computed(() => form.value.content.length);

const canSubmit = computed(() =>
  form.value.content.trim().length > 0 &&
  charCount.value <= 100000 &&
  !submitting.value
);

function handleFileUpload(uploadFile) {
  const file = uploadFile.raw;
  if (!file) return;
  const reader = new FileReader();
  reader.onload = (e) => {
    form.value.content = e.target.result;
    if (!form.value.title && file.name.endsWith('.txt')) {
      form.value.title = file.name.replace('.txt', '');
    }
  };
  reader.readAsText(file, 'UTF-8');
}

async function handleSubmit() {
  contentError.value = '';
  if (!form.value.content.trim()) {
    contentError.value = '请输入小说内容';
    return;
  }
  if (charCount.value > 100000) {
    contentError.value = '文本过长，请限制在 100,000 字以内';
    return;
  }
  submitting.value = true;
  try {
    const taskId = await taskStore.submitNovel(
      form.value.title || '未命名作品',
      form.value.content,
      form.value.chapterCount
    );
    router.push(`/analyze/${taskId}`);
  } catch (err) {
    contentError.value = '提交失败: ' + (err.response?.data?.error || err.message);
  } finally {
    submitting.value = false;
  }
}
</script>

<style scoped>
.home-hero {
  text-align: center;
  padding: 40px 0 24px;
}
.home-title {
  font-size: 36px;
  font-weight: 700;
  color: #e94560;
  margin-bottom: 8px;
}
.home-subtitle {
  font-size: 16px;
  color: #888;
  margin-bottom: 16px;
}
.feature-tags {
  display: flex;
  gap: 8px;
  justify-content: center;
}
.upload-card {
  max-width: 800px;
  margin: 0 auto 40px;
  background: var(--color-surface, #1a1a2e);
  border: 1px solid #333;
}
.card-header-text {
  font-size: 18px;
  font-weight: 600;
}
.upload-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 8px;
}
.char-count {
  font-size: 12px;
  color: #888;
}
.char-count.over-limit {
  color: #e94560;
}
.error-text {
  color: #e94560;
  font-size: 13px;
  margin-top: 4px;
}
.how-it-works {
  max-width: 800px;
  margin: 0 auto;
  padding: 32px 0;
}
.how-it-works h2 {
  text-align: center;
  margin-bottom: 24px;
  color: #ccc;
}
</style>
