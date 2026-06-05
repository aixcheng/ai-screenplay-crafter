<template>
  <div class="page-container">
    <div class="review-header">
      <h1>知识图谱</h1>
      <div>
        <el-button @click="$router.push(`/screenplay/${taskId}`)">查看剧本 →</el-button>
      </div>
    </div>

    <div v-if="loading" class="loading">加载中...</div>

    <div v-else class="review-body">
      <el-card class="kg-card">
        <template #header>
          <span>人物关系网络 ({{ kgData.nodes.length }} 节点, {{ kgData.edges.length }} 关系)</span>
          <el-button size="small" @click="loadKG" :loading="kgLoading" style="float:right">刷新</el-button>
        </template>
        <div class="kg-legend">
          <span v-for="g in groups" :key="g.name" class="legend-item">
            <span class="legend-dot" :style="{background: g.color}"></span>
            {{ g.label }}({{ g.count }})
          </span>
        </div>
        <div ref="graphContainer" class="graph-container"></div>
      </el-card>

      <el-card v-if="characters.length" style="margin-top: 16px">
        <template #header><span>人物详情 ({{ characters.length }})</span></template>
        <el-table :data="characters" size="small" highlight-current-row @row-click="highlightNode">
          <el-table-column prop="name" label="姓名" width="80" />
          <el-table-column prop="role" label="角色" width="100">
            <template #default="{ row }">
              <el-tag :type="row.role === 'protagonist' ? 'danger' : row.role === 'antagonist' ? 'warning' : 'info'" size="small">{{ row.role }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="active_goal" label="目标" />
          <el-table-column label="弧光">
            <template #default="{ row }">
              <span v-if="row.arc">
                {{ row.arc.map(a => a.state).join(' → ') }}
              </span>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue';
import { useRoute } from 'vue-router';
import { useTaskStore } from '../stores/task';
import axios from 'axios';
import * as d3 from 'd3';

const route = useRoute(); const taskStore = useTaskStore();
const taskId = route.params.taskId;
const loading = ref(true);
const kgLoading = ref(false);
const characters = ref([]);
const kgData = ref({ nodes: [], edges: [] });
const graphContainer = ref(null);
const groups = ref([]);

const COLORS = {
  Person: '#e94560', Scene: '#00b4d8', ArcEvent: '#2ecc71',
  Theme: '#f0a500', Subplot: '#ffd93d', Location: '#9b59b6',
  Motif: '#6c5ce7', Prop: '#ff6b6b',
};

async function loadKG() {
  kgLoading.value = true;
  try {
    const { data } = await axios.get(`/api/kg/${taskId}`);
    kgData.value = data;
    await nextTick();
    renderGraph();
    updateLegend();
  } finally { kgLoading.value = false; }
}

function renderGraph() {
  const container = graphContainer.value;
  if (!container || !kgData.value.nodes.length) return;
  container.innerHTML = '';

  const W = container.clientWidth || 800;
  const H = container.clientHeight || 500;
  const svg = d3.select(container).append('svg').attr('width', W).attr('height', H);
  const g = svg.append('g');

  const zoom = d3.zoom().scaleExtent([0.3, 3]).on('zoom', (e) => g.attr('transform', e.transform));
  svg.call(zoom);

  const nodes = kgData.value.nodes.map(n => ({ ...n }));
  const edges = kgData.value.edges.map(e => ({ ...e }));
  const nodeMap = new Map(nodes.map(n => [n.id, n]));

  const sim = d3.forceSimulation(nodes)
    .force('link', d3.forceLink(edges).id(d => d.id).distance(80))
    .force('charge', d3.forceManyBody().strength(-200))
    .force('center', d3.forceCenter(W / 2, H / 2))
    .force('collision', d3.forceCollide(25));

  const link = g.append('g').selectAll('line')
    .data(edges).join('line')
    .attr('stroke', '#444').attr('stroke-width', d => Math.max(1, (d.intimacy || 1) * 0.5));

  const node = g.append('g').selectAll('g')
    .data(nodes).join('g').call(d3.drag()
      .on('start', (e, d) => { if (!e.active) sim.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y; })
      .on('drag', (e, d) => { d.fx = e.x; d.fy = e.y; })
      .on('end', (e, d) => { if (!e.active) sim.alphaTarget(0); d.fx = null; d.fy = null; }));

  node.append('circle').attr('r', d => d.group === 'Person' ? 8 : 5)
    .attr('fill', d => COLORS[d.group] || '#888')
    .attr('stroke', '#fff').attr('stroke-width', 1);

  node.append('text').text(d => d.label?.length > 6 ? d.label.slice(0, 6) + '..' : (d.label || ''))
    .attr('font-size', 10).attr('fill', '#ccc').attr('dy', 16).attr('text-anchor', 'middle');

  node.append('title').text(d => `${d.label} (${d.group})${d.role ? ' - ' + d.role : ''}`);

  sim.on('tick', () => {
    link.attr('x1', d => d.source.x).attr('y1', d => d.source.y)
        .attr('x2', d => d.target.x).attr('y2', d => d.target.y);
    node.attr('transform', d => `translate(${d.x},${d.y})`);
  });
}

function updateLegend() {
  const counts = {};
  kgData.value.nodes.forEach(n => { counts[n.group] = (counts[n.group] || 0) + 1; });
  groups.value = Object.entries(COLORS).map(([name, color]) => ({
    name, color, label: name, count: counts[name] || 0,
  })).filter(g => g.count > 0);
}

function highlightNode(row) {
  // 高亮选中的人物节点
  if (!graphContainer.value) return;
  d3.select(graphContainer.value).selectAll('circle')
    .attr('stroke', d => d.id === row.id ? '#fff' : '')
    .attr('stroke-width', d => d.id === row.id ? 3 : 1);
}

onMounted(async () => {
  taskStore.taskId = taskId;
  await taskStore.pollStatus();
  if (taskStore.phase1Output) {
    characters.value = taskStore.phase1Output.characters || [];
  }
  await loadKG();
  loading.value = false;
});
</script>

<style scoped>
.review-header { display: flex; justify-content: space-between; align-items: center; padding: 16px 0; }
.review-header h1 { font-size: 24px; color: #e94560; }
.review-body { max-width: 1200px; margin: 0 auto; }
.kg-card { margin-bottom: 16px; background: #1a1a2e; border: 1px solid #333; }
.kg-legend { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 8px; }
.legend-item { display: flex; align-items: center; gap: 4px; font-size: 12px; color: #aaa; }
.legend-dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
.graph-container { width: 100%; height: 500px; border: 1px solid #333; border-radius: 6px; background: #0f0f1a; overflow: hidden; }
.loading { text-align: center; padding: 60px; color: #888; }
</style>
