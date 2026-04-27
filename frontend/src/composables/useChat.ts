import { reactive, ref } from 'vue';
import { streamChat } from '@/services/chatService';
import type {
  AttachmentEvent,
  ChatEvent,
  ChatState,
  ErrorEvent,
  InterruptionEvent,
  TextEvent,
  TimelineItem,
  TimelineStepItem,
  ToolCallEvent,
  ToolResultEvent,
  WidgetPayload,
  WidgetSearchEvent,
} from '@/types/chat';
import {
  buildStepDetails,
  buildStepTitle,
  createErrorItem,
  createStepItem,
  createTextItem,
  createWidgetItem,
  normalizeSearchResults,
  normalizeWidgets,
  widgetTypeOf,
} from '@/utils/timeline';

function isTextEvent(event: ChatEvent): event is TextEvent {
  return event.type === 'text';
}

function isToolCallEvent(event: ChatEvent): event is ToolCallEvent {
  return event.type === 'tool_call';
}

function isToolResultEvent(event: ChatEvent): event is ToolResultEvent {
  return event.type === 'tool_result';
}

function isWidgetSearchEvent(event: ChatEvent): event is WidgetSearchEvent {
  return event.type === 'widget-search';
}

function isInterruptionEvent(event: ChatEvent): event is InterruptionEvent {
  return event.type === 'interruption';
}

function isErrorEvent(event: ChatEvent): event is ErrorEvent {
  return event.type === 'error';
}

function isAttachmentEvent(event: ChatEvent): event is AttachmentEvent {
  return event.type === 'attachments';
}

export function useChat() {
  const state = reactive<ChatState>({
    timeline: [],
    connected: false,
    loading: false,
  });

  const input = ref('');
  const error = ref('');
  let controller: AbortController | null = null;
  let latestSearchStepId: string | null = null;
  let interruptionCounter = 0;

  function resetSession() {
    state.timeline = [];
    error.value = '';
    latestSearchStepId = null;
    interruptionCounter = 0;
  }

  function appendTimelineItem(item: TimelineItem) {
    state.timeline.push(item);
    return item;
  }

  function lastItem() {
    return state.timeline[state.timeline.length - 1];
  }

  function appendText(text: string) {
    const last = lastItem();
    if (last?.type === 'text') {
      last.text += text;
      return;
    }
    appendTimelineItem(createTextItem(text));
  }

  function findLatestStep(name: string) {
    for (let index = state.timeline.length - 1; index >= 0; index -= 1) {
      const item = state.timeline[index];
      if (item && item.type === 'step' && item.name === name) {
        return item;
      }
    }
    return undefined;
  }

  function findStepById(stepId: string | null) {
    if (!stepId) {
      return undefined;
    }
    return state.timeline.find((item): item is TimelineStepItem => item.type === 'step' && item.id === stepId);
  }

  function appendWidget(widget: WidgetPayload) {
    const type = widgetTypeOf(widget);
    if (type === 'search') {
      const target = findStepById(latestSearchStepId);
      if (target) {
        target.searchResults.push(...normalizeSearchResults(widget.data));
        target.collapsed = false;
        return;
      }
    }
    appendTimelineItem(createWidgetItem(type, widget.data ?? widget));
  }

  function handleToolCall(event: ToolCallEvent) {
    const step = createStepItem(event.name, buildStepTitle(event.name, event.args));
    const { details, todos } = buildStepDetails(event.name, event.args);
    step.details = details;
    step.todos = todos;
    appendTimelineItem(step);

    if (event.name === 'baidu_search' || event.name === 'web_search') {
      latestSearchStepId = step.id;
      step.collapsed = false;
    }
  }

  function handleToolResult(event: ToolResultEvent) {
    const step = findLatestStep(event.name);
    if (!step) {
      return;
    }
    step.status = event.status === 'error' ? 'error' : 'done';
  }

  function handleInterruption(event: InterruptionEvent) {
    interruptionCounter += 1;
    if (typeof event.data === 'string') {
      appendTimelineItem({
        id: `interrupt-${interruptionCounter}`,
        type: 'interruption',
        title: '需要确认',
        message: event.data,
        options: [],
      });
      return;
    }

    appendTimelineItem({
      id: `interrupt-${interruptionCounter}`,
      type: 'interruption',
      title: event.data.title || '需要确认',
      message: event.data.message || '',
      options: (event.data.options || []).map((option) =>
        typeof option === 'string' ? option : option.label || JSON.stringify(option),
      ),
    });
  }

  function handleEvent(event: ChatEvent) {
    if (isTextEvent(event)) {
      appendText(event.data);
      return;
    }

    if (event.type === 'thinking') {
      return;
    }

    if (isToolCallEvent(event)) {
      handleToolCall(event);
      return;
    }

    if (isToolResultEvent(event)) {
      handleToolResult(event);
      if (event.name === 'widget_tool' && event.result) {
        normalizeWidgets(event.result).forEach(appendWidget);
      }
      return;
    }

    if (isWidgetSearchEvent(event)) {
      const target = findStepById(latestSearchStepId);
      if (target) {
        target.searchResults.push(...normalizeSearchResults(event.data));
        target.collapsed = false;
      }
      return;
    }

    if (isInterruptionEvent(event)) {
      handleInterruption(event);
      return;
    }

    if (isErrorEvent(event)) {
      appendTimelineItem(createErrorItem(event.message));
      return;
    }

    if (isAttachmentEvent(event)) {
      event.data.forEach((item) => appendWidget({ type: item.type, data: item.data }));
      return;
    }

    if (event.widget) {
      normalizeWidgets(event.widget).forEach(appendWidget);
    }
  }

  async function sendMessage() {
    const content = input.value.trim();
    if (!content || state.loading) {
      return;
    }

    resetSession();
    state.loading = true;
    state.connected = false;
    controller = new AbortController();

    try {
      await streamChat({
        input: content,
        signal: controller.signal,
        onEvent: (event) => {
          state.connected = true;
          handleEvent(event);
        },
      });
    } catch (err) {
      if ((err as Error).name !== 'AbortError') {
        error.value = err instanceof Error ? err.message : '请求失败';
        appendTimelineItem(createErrorItem(`连接失败：${error.value}`));
      }
    } finally {
      state.loading = false;
      controller = null;
    }
  }

  function stopMessage() {
    controller?.abort();
    state.loading = false;
  }

  function toggleStep(stepId: string) {
    const step = findStepById(stepId);
    if (!step) {
      return;
    }
    step.collapsed = !step.collapsed;
  }

  return {
    state,
    input,
    error,
    sendMessage,
    stopMessage,
    toggleStep,
  };
}
