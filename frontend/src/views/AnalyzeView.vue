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
      <!-- 人物表 -->
      <el-card v-if="characters.length > 0" class="character-table-card" shadow="hover"
               style="margin-bottom: 24px; background: #faf8f5">
        <template #header>
          <span><strong>📋 人物表</strong></span>
        </template>
        <div style="display: flex; flex-wrap: wrap; gap: 12px">
          <el-tag
            v-for="c in characters"
            :key="c.id"
            :type="c.role === 'protagonist' ? 'danger' : c.role === 'antagonist' ? '' : 'info'"
            size="large"
            style="padding: 8px 14px"
          >
            <strong>{{ c.name }}</strong>
            <span v-if="c.role === 'protagonist'" style="margin-left: 6px">（主角）</span>
            <span v-else-if="c.role === 'antagonist'" style="margin-left: 6px">（对手）</span>
            <br />
            <span style="font-size: 12px; color: #666">{{ c.active_goal || '' }}</span>
          </el-tag>
        </div>
      </el-card>

      <div class="batch-header" style="display: flex; justify-content: space-between; align-items: center">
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
          <template v-if="batchData.batch_statuses[i-1] === 'user_confirmed'">✅</template>
          <template v-else-if="batchData.batch_statuses[i-1] === 'awaiting_review'">⏳</template>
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

          <!-- 时间线：对白与动作交替 -->
          <div class="timeline-section">
            <h4>🎭 剧情时间线</h4>
            <div
              v-for="(item, tIdx) in getTimeline(scene)"
              :key="tIdx"
              style="margin-bottom: 12px; padding: 10px; border-left: 3px solid #ddd; border-radius: 4px"
              :style="{ borderLeftColor: item.type === 'dialogue' ? '#C4A089' : '#A8B5A2' }"
            >
              <!-- 对白条目 -->
              <div v-if="item.type === 'dialogue'" style="display: flex; align-items: flex-start; gap: 8px; flex-wrap: wrap">
                <el-tag size="small" type="warning" style="margin-right: 4px">💬 对白</el-tag>
                <span style="font-weight: bold; min-width: 70px">{{ getCharName(item.data.char) }}</span>
                <el-input
                  v-model="item.data.emotion"
                  size="small"
                  placeholder="情感"
                  style="width: 100px"
                />
                <span>：</span>
                <el-input
                  v-model="item.data.line"
                  size="small"
                  placeholder="编辑台词..."
                  style="flex: 1; min-width: 200px"
                />
                <span v-if="item.data.to" style="color: #888; white-space: nowrap">→ {{ getCharName(item.data.to) }}</span>
                <el-button
                  size="small"
                  type="danger"
                  :icon="'Delete'"
                  circle
                  @click="deleteTimelineItem(scene, tIdx)"
                  style="margin-left: auto"
                >✕</el-button>
              </div>

              <!-- 动作条目 -->
              <div v-else style="display: flex; align-items: center; gap: 8px">
                <el-tag size="small" type="success" style="margin-right: 4px">🎬 动作</el-tag>
                <el-input
                  v-model="item.data"
                  size="small"
                  placeholder="编辑动作描述..."
                  style="flex: 1"
                />
                <el-button
                  size="small"
                  type="danger"
                  circle
                  @click="deleteTimelineItem(scene, tIdx)"
                >✕</el-button>
              </div>
            </div>

            <div style="display: flex; gap: 8px; margin-top: 8px">
              <el-button size="small" type="primary" text @click="addTimelineItem(scene, 'dialogue')">
                + 添加对白
              </el-button>
              <el-button size="small" type="success" text @click="addTimelineItem(scene, 'action')">
                + 添加动作
              </el-button>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 操作按钮 -->
      <div class="batch-actions" style="margin-top: 24px; display: flex; gap: 12px; justify-content: center">
        <el-button @click="handleSave" :loading="saving" :disabled="saving">
          💾 保存
        </el-button>
        <el-button type="warning" @click="handleRegenerate" :loading="regenerating">
          重新生成本批
        </el-button>
        <el-button type="primary" @click="handleConfirm" :loading="saving">
          确认，继续下一批
        </el-button>
      </div>
    </div>

    <!-- 完成状态：剧本已生成，可下载 -->
    <div v-if="isCompleted" class="completion-section">
      <el-result icon="success" title="剧本生成完成！" sub-title="所有批次已确认，剧本已组装并校验完成">
        <template #extra>
          <div style="display: flex; flex-direction: column; align-items: center; gap: 12px">
            <div style="display: flex; gap: 12px; margin-bottom: 8px">
              <el-statistic title="场景数" :value="totalScenesCount" />
              <el-statistic title="人物数" :value="characters.length" />
              <el-statistic title="质量评分" :value="qualityScore" suffix="/ 10" />
            </div>
            <div style="display: flex; gap: 16px">
              <el-button type="primary" size="large" @click="downloadYaml">
                📥 下载剧本 YAML
              </el-button>
              <el-button size="large" @click="downloadReport">
                📄 下载评估报告
              </el-button>
            </div>
          </div>
        </template>
      </el-result>
    </div>

    <!-- 未开始状态 -->
    <div v-if="!phase1Active && !isCompleted && (!batchData || batchData.total_batches === 0)" class="empty-state">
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

const _tid = computed(() => route.params.taskId);
const batchData = ref(null);
const currentViewBatch = ref(1);
const currentBatchScenes = ref([]);
const regenerating = ref(false);
const saving = ref(false);

// 人物列表（从 phase1_output 获取）
const characters = computed(() => {
  return store.phase1Output?.characters || [];
});

// 人物名映射：char_001 → 张三
const charNameMap = computed(() => {
  const map = {};
  for (const c of characters.value) {
    map[c.id] = c.name;
    // 别名也映射
    if (c.aliases) {
      for (const alias of c.aliases) {
        map[alias] = c.name;
      }
    }
  }
  return map;
});

function getCharName(charId) {
  if (!charId) return "";
  return charNameMap.value[charId] || charId;
}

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

// 将场景的 dialogues 和 actions 合并为交替的时间线
function getTimeline(scene) {
  if (!scene._timeline) {
    const timeline = [];
    const dialogues = scene.dialogues || [];
    const actions = scene.actions || [];
    const maxLen = Math.max(dialogues.length, actions.length);
    for (let i = 0; i < maxLen; i++) {
      if (i < dialogues.length) {
        timeline.push({ type: "dialogue", data: dialogues[i] });
      }
      if (i < actions.length) {
        timeline.push({ type: "action", data: actions[i] });
      }
    }
    scene._timeline = timeline;
  }
  return scene._timeline;
}

// 重建时间线（增删后调用）
function rebuildTimeline(scene) {
  const timeline = scene._timeline || [];
  scene.dialogues = timeline.filter(t => t.type === "dialogue").map(t => t.data);
  scene.actions = timeline.filter(t => t.type === "action").map(t => t.data);
  delete scene._timeline;
}

function addTimelineItem(scene, type) {
  if (!scene._timeline) getTimeline(scene);
  if (type === "dialogue") {
    scene._timeline.push({
      type: "dialogue",
      data: { char: "", line: "", emotion: "", action: "", to: "", mode: "on_screen" },
    });
  } else {
    scene._timeline.push({ type: "action", data: "" });
  }
}

function deleteTimelineItem(scene, tIdx) {
  if (!scene._timeline) return;
  scene._timeline.splice(tIdx, 1);
}

async function switchBatch(n) {
  // 切换前保存当前批的时间线修改
  if (currentBatchScenes.value.length > 0) {
    for (const scene of currentBatchScenes.value) {
      if (scene._timeline) rebuildTimeline(scene);
    }
  }

  currentViewBatch.value = n;
  const results = batchData.value?.batch_results || [];
  if (results[n - 1]) {
    currentBatchScenes.value = JSON.parse(JSON.stringify(results[n - 1].scenes || []));
    return;
  }
  try {
    const data = await store.fetchBatch(n, _tid.value);
    currentBatchScenes.value = JSON.parse(JSON.stringify(data.scenes || []));
  } catch (e) {
    ElMessage.error("加载批次失败");
  }
}

async function handleRegenerate() {
  // 先同步时间线到原始数据
  for (const scene of currentBatchScenes.value) {
    if (scene._timeline) rebuildTimeline(scene);
  }

  regenerating.value = true;
  try {
    const edits = {};
    currentBatchScenes.value.forEach(s => { edits[s.id] = s; });
    const data = await store.regenerateBatch(currentViewBatch.value, edits, _tid.value);
    currentBatchScenes.value = JSON.parse(JSON.stringify(data.scenes || []));
    ElMessage.success("已重新生成本批");
  } catch (e) {
    ElMessage.error("重新生成失败: " + (e.response?.data?.error || e.message));
  } finally {
    regenerating.value = false;
  }
}

const isCompleted = computed(() => store.status === "COMPLETED");

const totalScenesCount = computed(() => {
  const batches = batchData.value?.batches || [];
  return batches.reduce((sum, b) => sum + b.length, 0);
});

const qualityScore = computed(() => {
  const p3 = store.phase3Output;
  if (!p3) return "?";
  return p3.weighted_total != null ? p3.weighted_total : "?";
});

function downloadYaml() {
  window.open(`/api/export/${_tid.value}`, "_blank");
}

async function downloadReport() {
  try {
    const resp = await fetch(`/api/report/${_tid.value}`);
    const data = await resp.json();
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `评估报告_${_tid.value}.json`;
    a.click();
    URL.revokeObjectURL(url);
  } catch (e) {
    ElMessage.error("下载报告失败");
  }
}

async function handleSave() {
  for (const scene of currentBatchScenes.value) {
    if (scene._timeline) rebuildTimeline(scene);
  }
  saving.value = true;
  try {
    await store.saveBatchEdits(currentViewBatch.value, currentBatchScenes.value, _tid.value);
    ElMessage.success("已保存");
  } catch (e) {
    ElMessage.error("保存失败: " + (e.response?.data?.error || e.message));
  } finally {
    saving.value = false;
  }
}

async function handleConfirm() {
  // 先同步时间线到原始数据
  for (const scene of currentBatchScenes.value) {
    if (scene._timeline) rebuildTimeline(scene);
  }

  saving.value = true;
  try {
    await store.saveBatchEdits(currentViewBatch.value, currentBatchScenes.value, _tid.value);
    ElMessage.success("已保存");
    await refreshStatus();
    if (store.status === "COMPLETED") {
      return;
    }
    if (currentViewBatch.value < (batchData.value?.total_batches || 0)) {
      switchBatch(currentViewBatch.value + 1);
    }
  } catch (e) {
    ElMessage.error("保存失败: " + (e.response?.data?.error || e.message));
  } finally {
    saving.value = false;
  }
}

// 定时轮询状态
let pollTimer = null;

onMounted(async () => {
  store.setTaskId(_tid.value);

  try {
    await store.fetchPhase1(_tid.value);
  } catch (e) {
    // 忽略
  }

  await refreshStatus();

  // 每 5 秒轮询一次状态（直到完成）
  pollTimer = setInterval(async () => {
    await store.pollStatus();
    if (store.status === "COMPLETED") {
      clearInterval(pollTimer);
      // 加载完成数据
      await refreshStatus();
    }
  }, 5000);
});

async function refreshStatus() {
  await store.pollStatus();
  const resp = await fetch(`/api/status/${_tid.value}`);
  const data = await resp.json();
  if (data.batch_data) {
    batchData.value = data.batch_data;
  } else if (data.total_batches) {
    batchData.value = data;
  }
  if (batchData.value?.current_batch > 0 && !isCompleted.value) {
    switchBatch(batchData.value.current_batch);
  }
  // 加载 phase3 质量评估数据
  if (data.phase3_output) {
    store.phase3Output = data.phase3_output;
  }
}
</script>

<style scoped>
.character-table-card {
  border: 1px solid #e8e0d5;
}
.timeline-section h4 {
  margin-bottom: 12px;
  color: #555;
}
.timeline-section {
  margin-top: 8px;
}
</style>
