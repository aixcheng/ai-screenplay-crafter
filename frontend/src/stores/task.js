import { defineStore } from "pinia";
import axios from "axios";

export const useTaskStore = defineStore("task", {
  state: () => ({
    taskId: null,
    status: null,
    title: "",
    phase1Output: null,
    phase2Output: null,
    phase3Output: null,
    screenplayYaml: null,
    error: null,
  }),
  actions: {
    async submitNovel(title, content, chapterCount = 3) {
      const { data } = await axios.post("/api/analyze", {
        title, content, chapter_count: chapterCount,
      });
      this.taskId = data.id;
      this.status = data.status;
      return data.id;
    },
    async pollStatus() {
      if (!this.taskId) return;
      const { data } = await axios.get(`/api/status/${this.taskId}`);
      this.status = data.status;
      this.error = data.error_message;
      if (data.phase1_output) this.phase1Output = data.phase1_output;
      if (data.phase2_output) this.phase2Output = data.phase2_output;
      if (data.phase3_output) this.phase3Output = data.phase3_output;
      return data.status;
    },
    async loadScreenplay() {
      if (!this.taskId) return;
      const { data } = await axios.get(`/api/screenplay/${this.taskId}`);
      this.screenplayYaml = data.screenplay_yaml || data;
      return this.screenplayYaml;
    },

    setTaskId(id) {
      this.taskId = id;
    },

    async fetchBatch(batchNum, taskId) {
      const tid = taskId || this.taskId;
      const { data } = await axios.get(`/api/batch/${tid}/${batchNum}`);
      return data;
    },

    async saveBatchEdits(batchNum, scenes, taskId) {
      const tid = taskId || this.taskId;
      const { data } = await axios.put(`/api/batch/${tid}/${batchNum}`, { scenes });
      return data;
    },

    async regenerateBatch(batchNum, edits = {}, taskId) {
      const tid = taskId || this.taskId;
      const { data } = await axios.post(
        `/api/batch/${tid}/${batchNum}/regenerate`,
        { edits }
      );
      return data;
    },

    async fetchPhase1(taskId) {
      const tid = taskId || this.taskId;
      const { data } = await axios.get(`/api/status/${tid}`);
      if (data.phase1_output) this.phase1Output = data.phase1_output;
      return data;
    },
  },
});
