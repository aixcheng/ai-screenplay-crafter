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
    <div v-if="batchData && batchData.total_batches > 0 && !isCompleted" class="batch-section">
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
            <span v-if="c.role === 'protagonist'">（主角）</span>
            <span v-else-if="c.role === 'antagonist'">（对手）</span>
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

      <!-- 密度警告 -->
      <el-alert
        v-if="density && !density.pass"
        type="warning"
        :closable="false"
        style="margin-bottom: 16px"
      >
        <template #title>
          密度评分 {{ density.average_score }}/10 — 建议审视以下场景后选择「重新生成本批」
        </template>
        <div v-for="d in density.low_density_scenes" :key="d.scene_id" style="margin-top: 4px; font-size: 13px">
          <strong>{{ d.scene_id }}</strong>（{{ d.scene_type }}场景，{{ d.timeline_count }}条时间线）：
          <span v-for="(issue, i) in d.issues" :key="i">
            {{ issue.detail }}{{ i < d.issues.length - 1 ? '；' : '' }}
          </span>
        </div>
      </el-alert>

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

          <!-- 时间线 -->
          <div class="timeline-section">
            <h4>🎭 剧情时间线</h4>

            <div v-if="getTimeline(scene).length === 0" style="color: #ccc; padding: 20px; text-align: center">
              暂无非对话内容，点击下方按钮添加
            </div>

            <div
              v-for="(item, tIdx) in getTimeline(scene)"
              :key="tIdx"
              style="margin-bottom: 10px; padding: 10px 10px 10px 14px; border-left: 3px solid #ddd; border-radius: 4px; background: #fafafa"
              :style="{ borderLeftColor: itemBorderColor(item.type) }"
            >
              <!-- 场景转换 -->
              <div v-if="item.type === 'transition'" style="display: flex; align-items: center; gap: 8px">
                <el-tag size="small" type="info" style="min-width: 60px; text-align: center">🎥 转场</el-tag>
                <el-input v-model="item.data" size="small" placeholder="场景转换描述，如：镜头切至庭院 / 张三穿过走廊来到前厅..." style="flex: 1" />
                <el-button size="small" @click="moveTimelineItem(scene, tIdx, -1)" :disabled="tIdx === 0" circle>↑</el-button>
                <el-button size="small" @click="moveTimelineItem(scene, tIdx, 1)" :disabled="tIdx === getTimeline(scene).length - 1" circle>↓</el-button>
                <el-button size="small" type="danger" circle @click="deleteTimelineItem(scene, tIdx)">✕</el-button>
              </div>

              <!-- 对白 -->
              <div v-else-if="item.type === 'dialogue'" style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap">
                <el-tag size="small" type="warning" style="min-width: 60px; text-align: center">💬 对白</el-tag>

                <el-select v-model="item.data.char" size="small" placeholder="说话者" style="width: 110px" filterable>
                  <el-option v-for="c in characters" :key="c.id" :label="c.name" :value="c.id" />
                </el-select>

                <el-input v-model="item.data.emotion" size="small" placeholder="情感" style="width: 90px" />

                <span style="font-weight: bold">：</span>

                <el-input v-model="item.data.line" size="small" placeholder="台词..." style="flex: 1; min-width: 160px" />

                <span style="color: #888; font-size: 12px; white-space: nowrap">→</span>

                <el-select v-model="item.data.to" size="small" placeholder="对话对象" style="width: 110px" clearable filterable>
                  <el-option v-for="c in characters" :key="c.id" :label="c.name" :value="c.id" />
                </el-select>

                <el-button size="small" @click="moveTimelineItem(scene, tIdx, -1)" :disabled="tIdx === 0" circle>↑</el-button>
                <el-button size="small" @click="moveTimelineItem(scene, tIdx, 1)" :disabled="tIdx === getTimeline(scene).length - 1" circle>↓</el-button>
                <el-button size="small" type="danger" circle @click="deleteTimelineItem(scene, tIdx)">✕</el-button>
              </div>

              <!-- 动作 -->
              <div v-else style="display: flex; align-items: center; gap: 8px">
                <el-tag size="small" type="success" style="min-width: 60px; text-align: center">🎬 动作</el-tag>
                <el-input v-model="item.data" size="small" placeholder="动作描述..." style="flex: 1" />
                <el-button size="small" @click="moveTimelineItem(scene, tIdx, -1)" :disabled="tIdx === 0" circle>↑</el-button>
                <el-button size="small" @click="moveTimelineItem(scene, tIdx, 1)" :disabled="tIdx === getTimeline(scene).length - 1" circle>↓</el-button>
                <el-button size="small" type="danger" circle @click="deleteTimelineItem(scene, tIdx)">✕</el-button>
              </div>
            </div>

            <div style="display: flex; gap: 8px; margin-top: 12px">
              <el-button size="small" type="primary" text @click="addTimelineItem(scene, 'dialogue')">
                + 对白
              </el-button>
              <el-button size="small" type="success" text @click="addTimelineItem(scene, 'action')">
                + 动作
              </el-button>
              <el-button size="small" type="info" text @click="addTimelineItem(scene, 'transition')">
                + 转场描述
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
          {{ isLastBatch ? '确认，完成创作' : '确认，继续下一批' }}
        </el-button>
      </div>
    </div>

    <!-- 完成状态 -->
    <div v-if="isCompleted" class="completion-section">
      <el-result icon="success" title="剧本生成完成！" sub-title="所有批次已确认，剧本已组装并校验完成">
        <template #extra>
          <div style="display: flex; flex-direction: column; align-items: center; gap: 12px">
            <div style="display: flex; gap: 12px; margin-bottom: 8px">
              <el-statistic title="场景数" :value="totalScenesCount" />
              <el-statistic title="人物数" :value="characters.length" />
              <el-statistic title="质量评分" :value="qualityScore" suffix="/ 10" />
            </div>
            <div style="display: flex; gap: 16px; margin-bottom: 16px">
              <el-button type="primary" size="large" @click="downloadYaml">📥 下载剧本 YAML</el-button>
              <el-button size="large" @click="downloadReport">📄 下载评估报告</el-button>
            </div>
            <el-button size="large" @click="router.push('/projects')">← 返回我的剧本</el-button>
          </div>
        </template>
      </el-result>
    </div>

    <!-- 未开始 -->
    <div v-if="!phase1Active && !isCompleted && (!batchData || batchData.total_batches === 0)" class="empty-state">
      <p>等待任务启动...</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useTaskStore } from "../stores/task";
import { ElMessage } from "element-plus";

const router = useRouter();
const route = useRoute();
const store = useTaskStore();

const _tid = computed(() => route.params.taskId);
const batchData = ref(null);
const currentViewBatch = ref(1);
const currentBatchScenes = ref([]);
const regenerating = ref(false);
const saving = ref(false);
const density = ref(null);

const characters = computed(() => store.phase1Output?.characters || []);

const charNameMap = computed(() => {
  const map = {};
  for (const c of characters.value) {
    map[c.id] = c.name;
    if (c.aliases) {
      for (const alias of c.aliases) map[alias] = c.name;
    }
  }
  return map;
});

function getCharName(charId) {
  if (!charId) return "";
  return charNameMap.value[charId] || charId;
}

function itemBorderColor(type) {
  if (type === "dialogue") return "#E6A23C";
  if (type === "action") return "#67C23A";
  if (type === "transition") return "#909399";
  return "#ddd";
}

const isCompleted = computed(() => store.status === "COMPLETED");
const isLastBatch = computed(() => currentViewBatch.value === (batchData.value?.total_batches || 0));

const totalScenesCount = computed(() => {
  const batches = batchData.value?.batches || [];
  return batches.reduce((sum, b) => sum + b.length, 0);
});

const qualityScore = computed(() => {
  const p3 = store.phase3Output;
  return p3?.weighted_total != null ? p3.weighted_total : "?";
});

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

// 时间线：保持原始顺序，不做强制交替
// 首次加载时从 dialogues + actions + transitions 按序合并
function getTimeline(scene) {
  if (!scene._timeline) {
    // 优先使用 Agent ④ 输出的 timeline 数组（统一顺序）
    if (scene.timeline && Array.isArray(scene.timeline)) {
      scene._timeline = scene.timeline.map(item => ({
        type: item.type || "action",
        data: item.type === "dialogue"
          ? { char: item.char || "", line: item.line || "", emotion: item.emotion || "",
              action: item.action || "", to: item.to || "", mode: item.mode || "on_screen" }
          : (item.description || ""),
      }));
    } else {
      // 兼容旧格式：从 dialogues + actions 交替构建
      const timeline = [];
      const dialogues = scene.dialogues || [];
      const actions = scene.actions || [];
      const maxLen = Math.max(dialogues.length, actions.length);
      for (let i = 0; i < maxLen; i++) {
        if (i < dialogues.length) timeline.push({ type: "dialogue", data: { ...dialogues[i] } });
        if (i < actions.length) timeline.push({ type: "action", data: typeof actions[i] === "string" ? actions[i] : (actions[i].description || "") });
      }
      scene._timeline = timeline;
    }
  }
  return scene._timeline;
}

function rebuildTimeline(scene) {
  const tl = scene._timeline || [];
  // 序列化为 timeline 格式
  scene.timeline = tl.map(item => {
    if (item.type === "dialogue") {
      return { type: "dialogue", ...item.data };
    } else if (item.type === "transition") {
      return { type: "transition", description: item.data };
    }
    return { type: "action", description: typeof item.data === "string" ? item.data : "" };
  });
  // 兼容旧格式
  scene.dialogues = tl.filter(t => t.type === "dialogue").map(t => t.data);
  scene.actions = tl.filter(t => t.type === "action").map(t => t.data);
  scene.transitions = tl.filter(t => t.type === "transition").map(t => t.data);
  delete scene._timeline;
}

function addTimelineItem(scene, type) {
  if (!scene._timeline) getTimeline(scene);
  if (type === "dialogue") {
    scene._timeline.push({
      type: "dialogue",
      data: { char: "", line: "", emotion: "", action: "", to: "", mode: "on_screen" },
    });
  } else if (type === "action") {
    scene._timeline.push({ type: "action", data: "" });
  } else if (type === "transition") {
    scene._timeline.push({ type: "transition", data: "" });
  }
}

function deleteTimelineItem(scene, tIdx) {
  if (!scene._timeline) return;
  scene._timeline.splice(tIdx, 1);
}

function moveTimelineItem(scene, tIdx, direction) {
  if (!scene._timeline) return;
  const arr = scene._timeline;
  const newIdx = tIdx + direction;
  if (newIdx < 0 || newIdx >= arr.length) return;
  [arr[tIdx], arr[newIdx]] = [arr[newIdx], arr[tIdx]];
}

function syncTimeline(scene) {
  if (scene._timeline) rebuildTimeline(scene);
}

function deepCopyScenes(scenes) {
  return JSON.parse(JSON.stringify(scenes));
}

async function switchBatch(n) {
  if (currentBatchScenes.value.length > 0) {
    for (const scene of currentBatchScenes.value) syncTimeline(scene);
  }
  currentViewBatch.value = n;
  const results = batchData.value?.batch_results || [];
  if (results[n - 1]) {
    currentBatchScenes.value = deepCopyScenes(results[n - 1].scenes || []);
    return;
  }
  try {
    const data = await store.fetchBatch(n, _tid.value);
    currentBatchScenes.value = deepCopyScenes(data.scenes || []);
    density.value = data.density || null;
    return;
  } catch (e) {
    ElMessage.error("加载批次失败");
  }
}
// 从缓存加载时也获取 density
if (batchData.value?.batch_density) {
  density.value = batchData.value.batch_density[String(n - 1)] || null;
} else {
  density.value = null;
}

async function handleSave() {
  for (const scene of currentBatchScenes.value) syncTimeline(scene);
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

async function handleRegenerate() {
  for (const scene of currentBatchScenes.value) syncTimeline(scene);
  regenerating.value = true;
  try {
    const edits = {};
    currentBatchScenes.value.forEach(s => { edits[s.id] = s; });

    // 附带密度反馈，让 Agent ④ 针对性修正
    if (density.value && !density.value.pass) {
      const issues = [];
      for (const d of density.value.low_density_scenes || []) {
        for (const issue of d.issues || []) {
          issues.push(`[${d.scene_id}] ${issue.detail}`);
        }
      }
      edits._density_feedback = `密度评分${density.value.average_score}/10。请修复以下问题：\n` + issues.join("\n");
    }

    const data = await store.regenerateBatch(currentViewBatch.value, edits, _tid.value);
    currentBatchScenes.value = deepCopyScenes(data.scenes || []);
    ElMessage.success("已重新生成本批");
  } catch (e) {
    ElMessage.error("重新生成失败: " + (e.response?.data?.error || e.message));
  } finally {
    regenerating.value = false;
  }
}

async function handleConfirm() {
  for (const scene of currentBatchScenes.value) syncTimeline(scene);
  saving.value = true;

  try {
    const resp = await store.saveBatchEdits(currentViewBatch.value, currentBatchScenes.value, _tid.value);

    // Pipeline 已完成 → 轮询等待 staging+Phase3 完成
    if (resp?.next === "completed") {
      ElMessage.success("正在生成最终剧本和评估报告...");
      for (let i = 0; i < 60; i++) {
        await new Promise(r => setTimeout(r, 2000));
        await store.pollStatus();
        if (store.status === "COMPLETED") {
          await refreshStatus();
          ElMessage.success("剧本创作完成！");
          return;
        }
      }
      ElMessage.warning("生成超时，请刷新页面查看");
      return;
    }

    if (store.status === "COMPLETED") {
      ElMessage.success("剧本创作完成！");
      await refreshStatus();
      return;
    }

    ElMessage.success("已保存");
    await refreshStatus();

    // 后端生成了下一批
    const nextBatch = resp?.next_batch;
    if (nextBatch && nextBatch <= (batchData.value?.total_batches || 0)) {
      await new Promise(r => setTimeout(r, 1500));
      await refreshStatus();
      switchBatch(nextBatch);
      return;
    }
  } catch (e) {
    ElMessage.error("保存失败: " + (e.response?.data?.error || e.message));
  } finally {
    saving.value = false;
  }
}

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

let eventSource = null;

onMounted(async () => {
  store.setTaskId(_tid.value);
  try { await store.fetchPhase1(_tid.value); } catch (e) { /* 忽略 */ }
  await refreshStatus();

  // 使用 SSE 替代轮询
  eventSource = new EventSource(`/api/status/${_tid.value}/stream`);
  eventSource.onmessage = async (e) => {
    try {
      const payload = JSON.parse(e.data);
      store.status = payload.status;
      if (payload.status === "COMPLETED" || payload.status === "FAILED") {
        eventSource.close();
        await refreshStatus();
      }
    } catch (_) { /* ignore parse errors */ }
  };
  eventSource.onerror = () => {
    // SSE 断开时回退到轮询
    eventSource?.close();
    let retries = 0;
    const fallback = setInterval(async () => {
      await store.pollStatus();
      if (store.status === "COMPLETED" || store.status === "FAILED" || ++retries > 30) {
        clearInterval(fallback);
        if (store.status === "COMPLETED") await refreshStatus();
      }
    }, 5000);
  };
});

async function refreshStatus() {
  await store.pollStatus();
  const resp = await fetch(`/api/status/${_tid.value}`);
  const data = await resp.json();
  if (data.batch_data) batchData.value = data.batch_data;
  else if (data.total_batches) batchData.value = data;
  if (batchData.value?.current_batch > 0 && !isCompleted.value) {
    switchBatch(batchData.value.current_batch);
  }
  if (data.phase3_output) store.phase3Output = data.phase3_output;
}
</script>

<style scoped>
.character-table-card { border: 1px solid #e8e0d5; }
.timeline-section h4 { margin-bottom: 12px; color: #555; }
.timeline-section { margin-top: 8px; }
</style>
