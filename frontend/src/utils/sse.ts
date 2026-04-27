import type { ChatEvent } from '@/types/chat';

const STREAM_PREFIX = 'data:';

export function parseSseChunk(chunk: string): ChatEvent[] {
  return chunk
    .split('\n\n')
    .map((block) => block.trim())
    .filter(Boolean)
    .flatMap((block) => {
      const line = block
        .split('\n')
        .find((item) => item.startsWith(STREAM_PREFIX));

      if (!line) {
        return [];
      }

      const payload = line.slice(STREAM_PREFIX.length).trim();
      if (!payload) {
        return [];
      }

      try {
        return [JSON.parse(payload) as ChatEvent];
      } catch (error) {
        console.warn('无法解析 SSE 数据', error, payload);
        return [];
      }
    });
}
