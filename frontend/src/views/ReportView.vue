<template>
  <div class="page-container">
    <div class="report-header">
      <h1>评估报告</h1>
      <el-button @click="$router.push(`/screenplay/${taskId}`)">返回剧本</el-button>
    </div>

    <div v-if="loading" class="loading"><el-icon class="is-loading"><Loading /></el-icon> 加载中...</div>

    <div v-else-if="report" class="report-body">
      <!-- Score summary -->
      <el-card class="score-card">
        <template #header><span>综合评分: {{ report.weighted_total?.toFixed(1) || '-' }} / 10</span></template>
        <div class="radar-container">
          <svg viewBox="0 0 300 300" class="radar-chart">
            <polygon v-for="ring in [1,2,3,4,5]" :key="ring"
              :points="getRingPoints(ring * 0.2 * 120)"
              fill="none" stroke="#333" stroke-width="0.5" />
            <line v-for="(axis, i) in axes" :key="'axis'+i"
              :x1="150" :y1="150"
              :x2="150 + Math.cos(angle(i) - Math.PI/2) * 120"
              :y2="150 + Math.sin(angle(i) - Math.PI/2) * 120"
              stroke="#333" stroke-width="0.5" />
            <polygon :points="scorePoints" fill="rgba(233,69,96,0.3)" stroke="#e94560" stroke-width="2" />
            <circle v-for="(point, i) in scoreDots" :key="'dot'+i"
              :cx="point.x" :cy="point.y" r="3" fill="#e94560" />
            <text v-for="(axis, i) in axes" :key="'label'+i"
              :x="150 + Math.cos(angle(i) - Math.PI/2) * 145"
              :y="150 + Math.sin(angle(i) - Math.PI/2) * 145"
              text-anchor="middle" dominant-baseline="middle"
              fill="#888" font-size="11">{{ axis }}</text>
          </svg>
        </div>
        <div class="score-details">
          <div v-for="(s, key) in report.scores" :key="key" class="score-item">
            <span class="score-label">{{ dimLabels[key] || key }}</span>
            <el-progress :percentage="s.score * 10" :color="scoreColor(s.score)" :stroke-width="8" />
            <span class="score-value">{{ s.score }}/10</span>
          </div>
        </div>
      </el-card>

      <!-- Issues -->
      <el-card v-if="report.issues?.length" class="issues-card">
        <template #header><span>出现问题 ({{ report.issues.length }})</span></template>
        <div v-for="(issue, i) in report.issues" :key="i" class="issue-item" @click="goToScene(issue.location)">
          <el-tag :type="issue.severity === 'high' ? 'danger' : 'warning'" size="small">{{ issue.severity }}</el-tag>
          <span class="issue-loc">{{ issue.location }}</span>
          <span class="issue-desc">{{ issue.description }}</span>
        </div>
      </el-card>

      <!-- Highlights -->
      <el-card v-if="report.highlights?.length" class="highlights-card">
        <template #header><span>亮点</span></template>
        <div v-for="(h, i) in report.highlights" :key="i" class="highlight-item">
          <span class="highlight-loc">{{ h.location }}</span>
          <span>{{ h.description }}</span>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import axios from 'axios';

const route = useRoute(); const router = useRouter();
const taskId = route.params.taskId;
const loading = ref(true);
const report = ref(null);

const axes = ['连贯性', '冲突密度', '对白自然度', '空间合理性', '弧光完整'];
const dimLabels = { coherence: '连贯性', conflict: '冲突密度', dialogue: '对白自然度', spatial: '空间合理性', arc: '弧光完整' };
const dimKeys = ['coherence', 'conflict', 'dialogue', 'spatial', 'arc'];

function angle(i) { return (Math.PI * 2 / 5) * i; }
function getRingPoints(r) {
  return axes.map((_, i) => {
    const x = 150 + Math.cos(angle(i) - Math.PI/2) * r;
    const y = 150 + Math.sin(angle(i) - Math.PI/2) * r;
    return `${x},${y}`;
  }).join(' ');
}
const scorePoints = computed(() => {
  if (!report.value?.scores) return '';
  return dimKeys.map((k, i) => {
    const s = (report.value.scores[k]?.score || 5) / 10;
    const x = 150 + Math.cos(angle(i) - Math.PI/2) * 120 * s;
    const y = 150 + Math.sin(angle(i) - Math.PI/2) * 120 * s;
    return `${x},${y}`;
  }).join(' ');
});
const scoreDots = computed(() => {
  if (!report.value?.scores) return [];
  return dimKeys.map((k, i) => {
    const s = (report.value.scores[k]?.score || 5) / 10;
    return { x: 150 + Math.cos(angle(i) - Math.PI/2) * 120 * s, y: 150 + Math.sin(angle(i) - Math.PI/2) * 120 * s };
  });
});
function scoreColor(s) { return s >= 8 ? '#2ecc71' : s >= 6 ? '#f0a500' : '#e94560'; }
function goToScene(loc) { if (loc) router.push(`/screenplay/${taskId}`); }

onMounted(async () => {
  try {
    const { data } = await axios.get(`/api/report/${taskId}`);
    report.value = data;
  } catch { report.value = null; }
  finally { loading.value = false; }
});
</script>

<style scoped>
.report-header { display: flex; justify-content: space-between; align-items: center; padding: 16px 0; }
.report-header h1 { font-size: 24px; color: #e94560; }
.report-body { max-width: 900px; margin: 0 auto; display: flex; flex-direction: column; gap: 16px; }
.loading { text-align: center; padding: 60px; color: #888; }
.radar-container { display: flex; justify-content: center; margin-bottom: 16px; }
.radar-chart { width: 300px; height: 300px; }
.score-details { display: flex; flex-direction: column; gap: 8px; }
.score-item { display: flex; align-items: center; gap: 12px; }
.score-label { width: 70px; font-size: 13px; color: #ccc; }
.score-value { width: 40px; text-align: right; color: #e0e0e0; font-weight: 600; }
.issue-item { display: flex; align-items: center; gap: 8px; padding: 8px 0; border-bottom: 1px solid #222; cursor: pointer; }
.issue-item:hover { background: rgba(233,69,96,0.05); }
.issue-loc { color: #e94560; font-weight: 600; font-size: 12px; min-width: 40px; }
.issue-desc { color: #ccc; font-size: 13px; }
.highlight-item { padding: 6px 0; border-bottom: 1px solid #222; color: #ccc; }
.highlight-loc { color: #2ecc71; font-weight: 600; margin-right: 8px; }
</style>
