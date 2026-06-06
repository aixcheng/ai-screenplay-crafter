<template>
  <div class="page-container" style="max-width: 500px; margin: 0 auto; padding: 48px 24px">
    <h2 style="color: #fff; margin-bottom: 24px">📝 新建剧本项目</h2>

    <el-card style="background: #1a1a2e; border: 1px solid #2a2a3e">
      <el-form label-position="top">
        <el-form-item label="项目名称">
          <el-input v-model="name" placeholder="如：改编《红楼梦》第三回" size="large" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="notes" type="textarea" :rows="3"
                    placeholder="创作目标、注意事项等（可选）" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" size="large" @click="handleCreate" :loading="creating" style="width: 100%">
            创建项目
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <p v-if="error" style="color: #e94560; margin-top: 12px; text-align: center">{{ error }}</p>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import axios from "axios";
import { ElMessage } from "element-plus";

const router = useRouter();
const auth = useAuthStore();

const name = ref("");
const notes = ref("");
const creating = ref(false);
const error = ref("");

async function handleCreate() {
  error.value = "";
  if (!name.value.trim()) {
    error.value = "请填写项目名称";
    return;
  }

  creating.value = true;
  try {
    const { data } = await axios.post("/api/projects", {
      name: name.value.trim(),
      notes: notes.value.trim(),
    }, { headers: auth.getAuthHeader() });

    ElMessage.success("项目已创建");
    router.push(`/projects/${data.project.id}/submit`);
  } catch (e) {
    error.value = e.response?.data?.error || "创建失败";
  } finally {
    creating.value = false;
  }
}
</script>
