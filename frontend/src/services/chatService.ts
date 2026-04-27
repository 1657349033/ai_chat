import { CHAT_ENDPOINT } from '@/config/api';
import { parseSseChunk } from '@/utils/sse';
import type { ChatEvent } from '@/types/chat';

export interface StreamOptions {
  input: string;
  signal?: AbortSignal;
  onEvent: (event: ChatEvent) => void;
}

export async function streamChat({ input, signal, onEvent }: StreamOptions) {
  const url = `${CHAT_ENDPOINT}?input=${encodeURIComponent(input)}`;
  const response = await fetch(url, {
    method: 'GET',
    headers: {
      Accept: 'text/event-stream',
    },
    signal,
  });

  if (!response.ok) {
    throw new Error(`请求失败：${response.status}`);
  }

  if (!response.body) {
    throw new Error('浏览器不支持流式响应');
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) {
      break;
    }

    buffer += decoder.decode(value, { stream: true });
    const blocks = buffer.split('\n\n');
    buffer = blocks.pop() ?? '';

    for (const block of blocks) {
      const events = parseSseChunk(block + '\n\n');
      for (const event of events) {
        onEvent(event);
      }
    }
  }

  if (buffer.trim()) {
    const events = parseSseChunk(buffer);
    for (const event of events) {
      onEvent(event);
    }
  }
}
