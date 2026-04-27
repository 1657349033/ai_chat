<script setup lang="ts">
import { computed } from 'vue';
import type { TimelineStepItem } from '@/types/chat';
import { zhStatus } from '@/utils/timeline';

const props = defineProps<{
  step: TimelineStepItem;
  isLast?: boolean;
}>();

const emit = defineEmits<{
  toggle: [id: string];
}>();

const canToggle = computed(() => props.step.details.length > 0 || props.step.searchResults.length > 0 || (props.step.todos?.length ?? 0) > 0);
const statusClass = computed(() => {
  if (props.step.status === 'error') return 'is-error';
  if (props.step.status === 'running') return 'is-running';
  return 'is-done';
});
const statusText = computed(() => {
  if (props.step.status === 'error') return '失败';
  if (props.step.status === 'running') return '执行中';
  return '已完成';
});
</script>

<template>
  <article class="timeline-step" :class="[statusClass, { 'is-last': isLast, 'is-collapsed': step.collapsed }]">
    <div class="timeline-step__rail">
      <span class="timeline-step__dot" />
      <span class="timeline-step__line" />
    </div>

    <div class="timeline-step__main">
      <button class="timeline-step__header" type="button" @click="emit('toggle', step.id)">
        <span class="timeline-step__title">{{ step.title }}</span>
        <span class="timeline-step__meta">{{ canToggle ? (step.collapsed ? '展开' : '收起') : statusText }}</span>
      </button>

      <div v-if="!step.collapsed && canToggle" class="timeline-step__body">
        <ol v-if="step.todos?.length" class="timeline-step__todo-list">
          <li v-for="(todo, index) in step.todos" :key="`${step.id}-todo-${index}`">
            {{ todo.content }}（{{ zhStatus(todo.status) }}）
          </li>
        </ol>

        <div v-for="(detail, index) in step.details" :key="`${step.id}-detail-${index}`" class="timeline-step__detail">
          {{ detail }}
        </div>

        <div v-if="step.searchResults.length" class="search-result-box">
          <a
            v-for="(result, index) in step.searchResults"
            :key="`${step.id}-search-${index}`"
            class="search-result-box__item"
            :href="result.url || undefined"
            target="_blank"
            rel="noreferrer"
          >
            <div class="search-result-box__title">{{ result.title || result.url || '搜索结果' }}</div>
            <div v-if="result.content" class="search-result-box__content">{{ result.content }}</div>
            <div v-if="result.url" class="search-result-box__url">{{ result.url }}</div>
          </a>
        </div>
      </div>
    </div>
  </article>
</template>
