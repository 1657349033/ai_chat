<script setup lang="ts">
defineProps<{
  connected: boolean;
  loading: boolean;
  error?: string;
}>();
</script>

<template>
  <div class="status-inline">
    <span class="status-inline__dot" :class="{ 'is-on': connected, 'is-loading': loading }" />
    <span class="status-inline__text">{{ loading ? '处理中' : connected ? '在线' : '离线' }}</span>
    <span v-if="error" class="status-inline__error">{{ error }}</span>
  </div>
</template>
