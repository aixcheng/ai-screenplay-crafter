<template>
  <div class="step-indicator">
    <div v-for="(step, i) in steps" :key="i" class="step-item" :class="{ active: i <= current, done: i < current }">
      <div class="step-dot">{{ i < current ? '✓' : i + 1 }}</div>
      <span class="step-label">{{ step }}</span>
      <span v-if="i < steps.length - 1" class="step-line" :class="{ filled: i < current }"></span>
    </div>
  </div>
</template>

<script setup>
defineProps({ steps: { type: Array, default: () => [] }, current: { type: Number, default: 0 } });
</script>

<style scoped>
.step-indicator { display: flex; justify-content: center; align-items: center; padding: 16px 0; }
.step-item { display: flex; align-items: center; position: relative; }
.step-dot { width: 28px; height: 28px; border-radius: 50%; background: #333; color: #888; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 600; transition: all 0.3s; }
.step-item.active .step-dot { background: #e94560; color: #fff; }
.step-item.done .step-dot { background: #2ecc71; color: #fff; }
.step-label { margin-left: 6px; font-size: 12px; color: #666; white-space: nowrap; }
.step-item.active .step-label { color: #e0e0e0; }
.step-line { width: 40px; height: 2px; background: #333; margin: 0 8px; transition: background 0.3s; }
.step-line.filled { background: #2ecc71; }
</style>
