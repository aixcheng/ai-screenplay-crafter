<template>
  <div class="page-container">
    <!-- Phase 1 进度 -->
    <div v-if="phase1Active" class="progress-section">
      <el-steps :active="phase1Step" align-center>
        <el-step title="提交分析" />
        <el-step title="人物提取" />
        <el-step title="场景拆解" />
        <el-step title="弧光追踪" />
      </el-steps>
      <el-progress :percentage="phase1Percent" :stroke-width="8" style="margin-top: 24px" />
    </div>

    <!-- 分批预览区 -->
    <div v-if="batchData && batchData.total_batches > 0" class="batch-section">
      <div class="batch-header">
        <h2>剧本生成预览</h2>
        <el-tag type="info">第 {{ currentViewBatch }} / {{ batchData.total_batches }} 批</el-tag>
      </div>

      <div class="batch-tabs" style="margin: 16px 0">
        <el-button
          v-for="i in batchData.total_batches"
          :key="i"
          :type="currentViewBatch === i ? 'primary' : 'default'"
          size="small"
          @click="switchBatch(i)"
        >
          第 {{ i }} 批
          <template v-if="batchData.batch_statuses[i-1] === 'user_confirmed'">
            ✅
          </template>
          <template v-else-if="batchData.batch_statuses[i-1] === 'awaiting_review'">
            ⏳
          </template>
        </el-button>
      </div>

      <!-- 场景卡片 -->
      <div v-if="currentBatchScenes.length > 0" class="scenes-list">
        <el-card
          v-for="(scene, idx) in currentBatchScenes"
          :key="scene.id"
          class="scene-card"
          shadow="hover"
          style="margin-bottom: 20px"
        >
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center">
              <span><strong>场景 {{ totalSceneIndex(idx) }}</strong> — {{ scene.location }}</span>
              <el-tag size="small" type="warning">{{ scene.atmosphere }}</el-tag>
            </div>
          </template>

          <div style="color: #888; margin-bottom: 16px">
            <span>📍 {{ scene.location }}</span>
            <span style="margin-left: 16px">🕐 {{ scene.time }}</span>
          </div>

          <!-- 对白编辑区 -->
          <div class="dialogues-section">
            <h4>📝 对白</h4>
            <div v-for="(d, dIdx) in scene.dialogues" :key="dIdx"
                 style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px">
              <span style="min-width: 60px; font-weight: bold">{{ d.char }}</span>
              <span style="min-width: 50px; color: #888">（{{ d.emotion }}）</span>
              <el-input v-model="scene.dialogues[dIdx].line" size="small" placeholder="编辑台词..." style="flex: 1" />
              <span v-if="d.to" style="min-width: 60px; color: #888">→ {{ d.to }}</span>
            </div>
            <el-button size="small" text type="primary" @click="addDialogue(scene)">+ 添加对白</el-button>
          </div>

          <!-- 动作编辑区 -->
          <div class="actions-section" style="margin-top: 16px">
            <h4>🎬 动作</h4>
            <div v-for="(action, aIdx) in scene.actions" :key="aIdx" style="margin-bottom: 8px">
              <el-input v-model="scene.actions[aIdx]" size="small" placeholder="编辑动作描述..." />
            </div>
          </div>
        </el-card>
      </div>

      <!-- 操作按钮 -->
      <div class="batch-actions" style="margin-top: 24px; display: flex; gap: 12px; justify-content: center">
        <el-button type="warning" @click="handleRegenerate" :loading="regenerating">
          重新生成本批
        </el-button>
        <el-button type="primary" @click="handleConfirm" :loading="saving">
          确认，继续下一批
        </el-button>
      </div>
    </div>

    <!-- 未开始状态 -->
    <div v-if="!phase1Active && (!batchData || batchData.total_batches === 0)" class="empty-state">
      <p>等待任务启动...</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { useRoute } from "vue-router";
import { useTaskStore } from "../stores/task";
import { ElMessage } from "element-plus";

const route = useRoute();
const store = useTaskStore();

const taskId = computed(() => route.params.taskId);
const batchData = ref(null);
const currentViewBatch = ref(1);
const currentBatchScenes = ref([]);
const regenerating = ref(false);
const saving = ref(false);

const phase1Active = computed(() => {
  const s = store.status;
  return s === "PENDING" || s === "PHASE1_RUNNING" || s === "PHASE1_DONE";
});

const phase1Step = computed(() => {
  const s = store.status;
  if (s === "PENDING") return 0;
  if (s === "PHASE1_RUNNING") return 2;
  if (s === "PHASE1_DONE") return 4;
  return 0;
});

const phase1Percent = computed(() => {
  const s = store.status;
  if (s === "PHASE1_RUNNING") return 60;
  if (s === "PHASE1_DONE") return 100;
  return 10;
});

function totalSceneIndex(idx) {
  let total = 0;
  const batches = batchData.value?.batches || [];
  for (let i = 0; i < currentViewBatch.value - 1; i++) {
    total += (batches[i] || []).length;
  }
  return total + idx + 1;
}

async function switchBatch(n) {
  currentViewBatch.value = n;
  const results = batchData.value?.batch_results || [];
  if (results[n - 1]) {
    currentBatchScenes.value = results[n - 1].scenes || [];
    return;
  }
  try {
    const data = await store.fetchBatch(n);
    currentBatchScenes.value = data.scenes || [];
  } catch (e) {
    ElMessage.error("加载批次失败");
  }
}

function addDialogue(scene) {
  if (!scene.dialogues) scene.dialogues = [];
  scene.dialogues.push({
    char: "", line: "", emotion: "", action: "", to: "", mode: "on_screen"
  });
}

async function handleRegenerate() {
  regenerating.value = true;
  try {
    const edits = {};
    currentBatchScenes.value.forEach(s => { edits[s.id] = s; });
    const data = await store.regenerateBatch(currentViewBatch.value, edits);
    currentBatchScenes.value = data.scenes || [];
    ElMessage.success("已重新生成本批");
  } catch (e) {
    ElMessage.error("重新生成失败");
  } finally {
    regenerating.value = false;
  }
}

async function handleConfirm() {
  saving.value = true;
  try {
    await store.saveBatchEdits(currentViewBatch.value, currentBatchScenes.value);
    ElMessage.success("已保存");
    if (currentViewBatch.value < (batchData.value?.total_batches || 0)) {
      switchBatch(currentViewBatch.value + 1);
    }
  } catch (e) {
    ElMessage.error("保存失败");
  } finally {
    saving.value = false;
  }
}

onMounted(async () => {
  await store.pollStatus();
  const resp = await fetch(`/api/status/${taskId.value}`);
  const data = await resp.json();
  if (data.batch_data) {
    batchData.value = data.batch_data;
  } else if (data.total_batches) {
    batchData.value = data;
  }
  if (batchData.value?.current_batch > 0) {
    switchBatch(batchData.value.current_batch);
  }
});
</script>
