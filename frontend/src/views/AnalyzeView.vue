<template>
  <div class="page-container">
    <div class="analyze-header">
      <h1>分析进度</h1>
      <p v-if="taskStore.title" class="task-title">《{{ taskStore.title }}》</p>
    </div>

    <el-steps :active="stepIndex" align-center finish-status="success" process-status="process">
      <el-step title="人物提取" description="Agent ①" />
      <el-step title="情节拆解" description="Agent ②" />
      <el-step title="弧光追踪" description="Agent ③" />
      <el-step title="剧本生成" description="Agent ④" />
      <el-step title="空间调度" description="Agent ⑤" />
      <el-step title="终审校验" description="Agent ⑥" />
    </el-steps>

    <div class="status-card" :class="statusClass">
      <el-icon v-if="isRunning" class="is-loading" :size="24"><Loading /></el-icon>
      <span class="status-text">{{ statusMessage }}</span>
      <el-progress v-if="isRunning" :percentage="progressPercent" :show-text="false" :stroke-width="6" />
    </div>

    <div v-if="taskStore.error" class="error-card">
      <el-alert :title="taskStore.error" type="error" show-icon :closable="false" />
      <el-button type="primary" @click="$router.push('/')" style="margin-top: 16px">返回重试</el-button>
    </div>

    <div v-if="isComplete" class="next-actions">
      <el-button type="primary" @click="$router.push(`/review/${taskId}`)">查看元数据 →</el-button>
      <el-button type="success" @click="$router.push(`/screenplay/${taskId}`)">查看剧本 →</el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue';
import { useRoute } from 'vue-router';
import { useTaskStore } from '../stores/task';
import { Loading } from '@element-plus/icons-vue';

const route = useRoute();
const taskStore = useTaskStore();
const taskId = route.params.taskId;

const stepIndex = ref(0);
const isRunning = ref(true);
const isComplete = ref(false);
let pollTimer = null;

const STATUS_STEP_MAP = {
  PENDING: 0, PHASE1_RUNNING: 0, PHASE1_DONE: 2,
  PHASE2_RUNNING: 3, PHASE2_DONE: 4,
  PHASE3_RUNNING: 5, COMPLETED: 6, FAILED: -1,
};

const STATUS_MESSAGES = {
  PENDING: '任务已创建，等待处理...',
  PHASE1_RUNNING: '正在分析人物和情节...',
  PHASE1_DONE: '人物和场景分析完成，即将生成剧本...',
  PHASE2_RUNNING: '正在生成剧本和空间调度...',
  PHASE2_DONE: '剧本生成完成，准备终审校验...',
  PHASE3_RUNNING: '正在终审校验...',
  COMPLETED: '全部完成！',
  FAILED: '处理失败',
};

const statusMessage = computed(() => STATUS_MESSAGES[taskStore.status] || '处理中...');
const statusClass = computed(() => ({ error: taskStore.status === 'FAILED', success: taskStore.status === 'COMPLETED' }));
const progressPercent = computed(() => {
  const idx = STATUS_STEP_MAP[taskStore.status] ?? 0;
  return Math.min(Math.round((idx / 6) * 100), 95);
});

onMounted(() => {
  taskStore.taskId = taskId;
  pollTimer = setInterval(async () => {
    await taskStore.pollStatus();
    stepIndex.value = STATUS_STEP_MAP[taskStore.status] ?? stepIndex.value;
    if (taskStore.status === 'COMPLETED' || taskStore.status === 'FAILED') {
      isRunning.value = false;
      isComplete.value = taskStore.status === 'COMPLETED';
      clearInterval(pollTimer);
    }
  }, 2000);
});

onUnmounted(() => { if (pollTimer) clearInterval(pollTimer); });
</script>

<style scoped>
.analyze-header { text-align: center; padding: 24px 0; }
.analyze-header h1 { font-size: 28px; color: #e94560; }
.task-title { color: #888; margin-top: 8px; }
.status-card { max-width: 600px; margin: 32px auto; padding: 24px; background: #1a1a2e; border-radius: 8px; text-align: center; border: 1px solid #333; }
.status-card.error { border-color: #e94560; }
.status-card.success { border-color: #2ecc71; }
.status-text { display: block; margin: 12px 0; font-size: 16px; }
.error-card { max-width: 600px; margin: 24px auto; }
.next-actions { max-width: 600px; margin: 32px auto; display: flex; gap: 12px; justify-content: center; }
</style>
