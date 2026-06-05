<template>
  <div class="page-container">
    <div class="export-header">
      <h1>导出剧本</h1>
    </div>
    <el-card class="export-card">
      <template #header><span>导出选项</span></template>
      <div class="export-options">
        <el-button type="primary" size="large" @click="downloadYaml" :loading="loading">
          下载 YAML 剧本
        </el-button>
        <el-button type="default" size="large" disabled>
          下载 PDF（即将支持）
        </el-button>
      </div>
    </el-card>
    <div class="export-actions">
      <el-button @click="$router.push(`/screenplay/${taskId}`)">返回剧本</el-button>
      <el-button type="success" @click="$router.push('/')">开始新转换</el-button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue';
import { useRoute } from 'vue-router';
import axios from 'axios';

const route = useRoute();
const taskId = route.params.taskId;
const loading = ref(false);

async function downloadYaml() {
  loading.value = true;
  try {
    const { data } = await axios.get(`/api/screenplay/${taskId}`);
    const yamlStr = data.screenplay_yaml || JSON.stringify(data);
    const blob = new Blob([yamlStr], { type: 'text/yaml' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = `screenplay_${taskId}.yaml`;
    a.click();
    URL.revokeObjectURL(url);
  } finally { loading.value = false; }
}
</script>

<style scoped>
.export-header { padding: 16px 0; }
.export-header h1 { font-size: 24px; color: #e94560; }
.export-card { max-width: 600px; margin: 0 auto; }
.export-options { display: flex; gap: 16px; }
.export-actions { max-width: 600px; margin: 24px auto; display: flex; gap: 12px; justify-content: center; }
</style>
