<template>
  <div class="page-container">
    <div class="review-header">
      <h1>元数据确认</h1>
      <div>
        <el-button @click="$router.push(`/screenplay/${taskId}`)">查看剧本 →</el-button>
      </div>
    </div>
    <div v-if="loading" class="loading">加载中...</div>
    <div v-else class="review-body">
      <el-card v-if="characters.length">
        <template #header><span>人物 ({{ characters.length }})</span></template>
        <el-table :data="characters" size="small">
          <el-table-column prop="name" label="姓名" width="80" />
          <el-table-column prop="role" label="角色" width="100">
            <template #default="{ row }">
              <el-tag :type="row.role === 'protagonist' ? 'danger' : row.role === 'antagonist' ? '' : 'info'" size="small">{{ row.role }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="active_goal" label="目标" />
          <el-table-column label="特质">
            <template #default="{ row }">{{ (row.traits || []).join(', ') }}</template>
          </el-table-column>
        </el-table>
      </el-card>
      <el-card v-if="scenes.length" style="margin-top: 16px">
        <template #header><span>场景 ({{ scenes.length }})</span></template>
        <el-table :data="scenes" size="small" max-height="400">
          <el-table-column prop="id" label="ID" width="60" />
          <el-table-column prop="location" label="地点" width="120" />
          <el-table-column prop="time" label="时间" width="100" />
          <el-table-column label="冲突" width="180">
            <template #default="{ row }">{{ row.conflict?.description || '-' }}</template>
          </el-table-column>
          <el-table-column label="视觉分" width="80">
            <template #default="{ row }">{{ row.cinematic_weight }}</template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import { useRoute } from 'vue-router';
import { useTaskStore } from '../stores/task';

const route = useRoute(); const taskStore = useTaskStore();
const taskId = route.params.taskId;
const loading = ref(true);
const characters = ref([]);
const scenes = ref([]);

onMounted(async () => {
  taskStore.taskId = taskId;
  await taskStore.pollStatus();
  if (taskStore.phase1Output) {
    characters.value = taskStore.phase1Output.characters || [];
    scenes.value = taskStore.phase1Output.scenes || [];
  }
  loading.value = false;
});
</script>

<style scoped>
.review-header { display: flex; justify-content: space-between; align-items: center; padding: 16px 0; }
.review-header h1 { font-size: 24px; color: #e94560; }
.review-body { max-width: 1000px; margin: 0 auto; }
.loading { text-align: center; padding: 60px; color: #888; }
</style>
