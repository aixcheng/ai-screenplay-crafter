<template>
  <div class="page-container screenplay-layout">
    <div class="screenplay-header">
      <h1>剧本预览与编辑</h1>
      <div class="header-actions">
        <el-button @click="toggleView">{{ viewMode === 'split' ? '纯文本' : '分屏' }}</el-button>
        <el-button type="primary" @click="saveChanges" :loading="saving">保存修改</el-button>
        <el-button type="success" @click="$router.push(`/report/${taskId}`)">查看评估 →</el-button>
      </div>
    </div>

    <div class="screenplay-body" :class="{ 'split-mode': viewMode === 'split' }">
      <!-- Left: YAML Editor -->
      <div class="editor-pane" :class="{ full: viewMode === 'text' }">
        <el-input
          v-model="yamlContent"
          type="textarea"
          :rows="30"
          placeholder="剧本加载中..."
          class="yaml-editor"
        />
      </div>

      <!-- Right: Formatted Preview -->
      <div v-if="viewMode === 'split'" class="preview-pane">
        <div v-if="parsedPlay" class="play-preview">
          <h2 class="play-title">{{ parsedPlay.title }}</h2>
          <p class="play-meta">{{ parsedPlay.author }} · {{ parsedPlay.metadata?.total_scenes || 0 }} 场</p>

          <div v-for="act in parsedPlay.acts" :key="act.act" class="act-block">
            <h3 class="act-title">第{{ act.act }}幕 · {{ act.title }}</h3>
            <div v-for="scene in act.scenes" :key="scene.id" class="scene-card">
              <div class="scene-heading">
                <span class="scene-id">{{ scene.id }}</span>
                <span class="scene-location">{{ scene.location }}</span>
                <span class="scene-time">· {{ scene.time }}</span>
                <el-tag v-if="scene.cinematic_weight > 0.8" type="danger" size="small">关键场景</el-tag>
              </div>
              <div v-if="scene.staging" class="scene-staging">
                <p><strong>布局:</strong> {{ scene.staging.layout }}</p>
                <div v-if="scene.staging.positions?.length" class="positions">
                  <span v-for="pos in scene.staging.positions" :key="pos.char" class="pos-tag">
                    {{ pos.char }} @ {{ pos.at }} ({{ pos.level }})
                  </span>
                </div>
              </div>
              <div class="dialogues">
                <div v-for="(dlg, i) in scene.dialogues" :key="i" class="dialogue-line">
                  <span class="char-name">{{ dlg.char }}</span>
                  <span v-if="dlg.emotion" class="emotion">({{ dlg.emotion }})</span>
                  <span class="line-text">"{{ dlg.line }}"</span>
                  <span v-if="dlg.action" class="action">{{ dlg.action }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
        <div v-else class="preview-empty">YAML 解析中或格式不正确，请在左侧编辑器中查看</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue';
import { useRoute } from 'vue-router';
import { useTaskStore } from '../stores/task';
import axios from 'axios';
import yaml from 'js-yaml';

const route = useRoute();
const taskStore = useTaskStore();
const taskId = route.params.taskId;

const yamlContent = ref('');
const viewMode = ref('split');
const saving = ref(false);

const parsedPlay = computed(() => {
  try { return yaml.load(yamlContent.value)?.play || null; }
  catch { return null; }
});

onMounted(async () => {
  try {
    const { data } = await axios.get(`/api/screenplay/${taskId}`);
    if (data.screenplay_yaml) {
      yamlContent.value = data.screenplay_yaml;
    } else if (typeof data === 'string') {
      yamlContent.value = data;
    }
  } catch (err) {
    yamlContent.value = `# 加载失败: ${err.response?.data?.error || err.message}\n# 请确保任务已完成`;
  }
});

function toggleView() { viewMode.value = viewMode.value === 'split' ? 'text' : 'split'; }

async function saveChanges() {
  saving.value = true;
  try {
    await axios.put(`/api/review/${taskId}`, {
      screenplay_yaml: yamlContent.value,
    });
    ElMessage.success('剧本已保存');
  } catch (err) {
    ElMessage.error('保存失败: ' + (err.response?.data?.error || err.message));
  } finally {
    saving.value = false;
  }
}
</script>

<style scoped>
.screenplay-header { display: flex; justify-content: space-between; align-items: center; padding: 16px 0; }
.screenplay-header h1 { font-size: 24px; color: #e94560; }
.header-actions { display: flex; gap: 8px; }
.screenplay-body { display: flex; gap: 16px; height: calc(100vh - 140px); }
.screenplay-body.split-mode .editor-pane { flex: 1; }
.screenplay-body.split-mode .preview-pane { flex: 1; overflow-y: auto; padding: 16px; background: #1a1a2e; border-radius: 8px; border: 1px solid #333; }
.editor-pane.full { flex: 2; }
.yaml-editor { font-family: 'Courier New', monospace; font-size: 13px; height: 100%; }
.yaml-editor :deep(textarea) { background: #0f0f1a !important; color: #e0e0e0 !important; border-color: #333 !important; }
.play-title { font-size: 22px; color: #e94560; }
.play-meta { color: #888; margin-bottom: 16px; }
.act-title { margin: 16px 0 8px; color: #f0a500; }
.scene-card { background: #0f0f1a; border: 1px solid #333; border-radius: 6px; padding: 12px; margin-bottom: 8px; }
.scene-heading { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.scene-id { font-weight: 700; color: #e94560; }
.scene-location { color: #ccc; }
.scene-time { color: #888; font-size: 12px; }
.positions { display: flex; flex-wrap: wrap; gap: 4px; margin: 6px 0; }
.pos-tag { background: #333; color: #00b4d8; padding: 2px 8px; border-radius: 4px; font-size: 11px; }
.dialogue-line { padding: 4px 0; border-bottom: 1px solid #222; }
.char-name { font-weight: 600; color: #2ecc71; margin-right: 6px; }
.emotion { color: #888; font-size: 12px; margin-right: 6px; }
.line-text { color: #e0e0e0; }
.action { color: #f0a500; font-size: 12px; margin-left: 8px; font-style: italic; }
.preview-empty { text-align: center; color: #888; padding: 40px; }
</style>
