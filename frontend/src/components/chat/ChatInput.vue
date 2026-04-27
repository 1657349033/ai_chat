<script setup lang="ts">
const props = defineProps<{
  modelValue: string;
  loading: boolean;
}>();

const emit = defineEmits<{
  'update:modelValue': [value: string];
  submit: [];
  stop: [];
}>();
</script>

<template>
  <div class="composer">
    <textarea
      :value="props.modelValue"
      class="composer__field"
      rows="3"
      placeholder="输入你的问题，Ctrl + Enter 发送"
      @input="emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)"
      @keydown.ctrl.enter.prevent="emit('submit')"
    />

    <div class="composer__actions">
      <button class="composer__stop" type="button" :disabled="!props.loading" @click="emit('stop')">
        停止
      </button>
      <button class="composer__send" type="button" @click="emit('submit')">
        {{ props.loading ? '发送中...' : '发送' }}
      </button>
    </div>
  </div>
</template>
