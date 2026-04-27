<script setup lang="ts">
import type { TimelineItem } from '@/types/chat';
import TimelineStep from './TimelineStep.vue';

defineProps<{
  items: TimelineItem[];
}>();

const emit = defineEmits<{
  toggleStep: [id: string];
}>();
</script>

<template>
  <section class="timeline-panel">
    <div v-if="!items.length" class="timeline-panel__empty">
      先发送一条消息，系统会按步骤展示执行过程。
    </div>

    <template v-for="(item, index) in items" :key="item.id">
      <article v-if="item.type === 'text'" class="timeline-text">
        {{ item.text }}
      </article>

      <TimelineStep
        v-else-if="item.type === 'step'"
        :step="item"
        :is-last="index === items.length - 1"
        @toggle="emit('toggleStep', $event)"
      />

      <article v-else-if="item.type === 'interruption'" class="timeline-alert">
        <h3 class="timeline-alert__title">{{ item.title }}</h3>
        <p class="timeline-alert__message">{{ item.message }}</p>
        <ul v-if="item.options.length" class="timeline-alert__options">
          <li v-for="(option, optionIndex) in item.options" :key="`${item.id}-option-${optionIndex}`">
            {{ option }}
          </li>
        </ul>
      </article>

      <article v-else-if="item.type === 'error'" class="timeline-error">
        {{ item.message }}
      </article>

      <article v-else-if="item.type === 'widget'" class="timeline-widget">
        <p class="timeline-widget__label">{{ item.widgetType || 'widget' }}</p>
        <pre class="timeline-widget__content">{{ JSON.stringify(item.payload, null, 2) }}</pre>
      </article>
    </template>
  </section>
</template>
