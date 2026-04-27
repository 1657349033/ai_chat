import type {
  SearchResultItem,
  TimelineItem,
  TimelineStepItem,
  TodoDisplayItem,
  WidgetPayload,
} from '@/types/chat';

let timelineId = 0;

function nextId(prefix: string) {
  timelineId += 1;
  return `${prefix}-${timelineId}`;
}

export function createTextItem(text = ''): TimelineItem {
  return { id: nextId('text'), type: 'text', text };
}

export function createStepItem(name: string, title: string): TimelineStepItem {
  return {
    id: nextId('step'),
    type: 'step',
    name,
    title,
    status: 'running',
    collapsed: true,
    details: [],
    searchResults: [],
  };
}

export function createErrorItem(message: string): TimelineItem {
  return { id: nextId('error'), type: 'error', message };
}

export function createWidgetItem(widgetType: string, payload: unknown): TimelineItem {
  return { id: nextId('widget'), type: 'widget', widgetType, payload };
}

export function normalizeArgs(raw: unknown) {
  if (typeof raw === 'string') {
    try {
      return JSON.parse(raw) as Record<string, unknown>;
    } catch {
      return raw;
    }
  }
  return raw;
}

export function zhStatus(status?: string) {
  switch (status) {
    case 'completed':
      return '已完成';
    case 'in_progress':
      return '进行中';
    case 'pending':
    case 'todo':
      return '待处理';
    default:
      return status || '未知';
  }
}

export function buildStepTitle(name: string, args: unknown) {
  const parsed = normalizeArgs(args);
  if (!parsed || typeof parsed !== 'object') {
    return name;
  }

  const record = parsed as Record<string, unknown>;
  switch (name) {
    case 'baidu_search':
    case 'web_search':
      return `搜索 ${String(record.query || '')}`.trim();
    case 'write_todos':
      return '更新待办列表';
    case 'read_file':
      return `读取 ${String(record.path || record.file_path || '')}`.trim();
    case 'write_file':
      return `写入 ${String(record.path || record.file_path || '')}`.trim();
    case 'edit_file':
      return `编辑 ${String(record.path || record.file_path || '')}`.trim();
    case 'web_fetch':
      return `读取 ${String(record.url || '')}`.trim();
    case 'execute':
      return `执行 ${String(record.command || '').slice(0, 60)}`.trim();
    case 'widget_tool':
      return '展示内容';
    default:
      return name;
  }
}

export function buildStepDetails(name: string, args: unknown) {
  const parsed = normalizeArgs(args);
  const details: string[] = [];
  let todos: TodoDisplayItem[] | undefined;

  if (name === 'write_todos' && parsed && typeof parsed === 'object' && Array.isArray((parsed as { todos?: unknown[] }).todos)) {
    todos = ((parsed as { todos: Array<Record<string, unknown>> }).todos || []).map((todo) => ({
      content: String(todo.content || todo.task || todo.description || '未命名步骤'),
      status: String(todo.status || 'todo'),
    }));
    return { details, todos };
  }

  if ((name === 'baidu_search' || name === 'web_search') && parsed && typeof parsed === 'object') {
    details.push(`搜索内容：${String((parsed as Record<string, unknown>).query || '')}`);
    return { details, todos };
  }

  if ((name === 'read_file' || name === 'write_file' || name === 'edit_file') && parsed && typeof parsed === 'object') {
    details.push(`文件：${String((parsed as Record<string, unknown>).file_path || (parsed as Record<string, unknown>).path || '')}`);
    return { details, todos };
  }

  if (name === 'execute' && parsed && typeof parsed === 'object') {
    details.push(`命令：${String((parsed as Record<string, unknown>).command || '')}`);
    return { details, todos };
  }

  if (name === 'web_fetch' && parsed && typeof parsed === 'object') {
    details.push(`链接：${String((parsed as Record<string, unknown>).url || '')}`);
    return { details, todos };
  }

  if (typeof parsed === 'string') {
    details.push(parsed);
  } else if (parsed != null) {
    details.push(JSON.stringify(parsed, null, 2));
  }

  return { details, todos };
}

export function normalizeSearchResults(data: unknown): SearchResultItem[] {
  if (!Array.isArray(data)) {
    return [];
  }
  return data.map((item) => {
    if (!item || typeof item !== 'object') {
      return { title: String(item ?? '') };
    }
    const record = item as Record<string, unknown>;
    return {
      title: typeof record.title === 'string' ? record.title : undefined,
      url: typeof record.url === 'string' ? record.url : undefined,
      content: typeof record.content === 'string' ? record.content : undefined,
    };
  });
}

export function normalizeWidgets(widget: unknown): WidgetPayload[] {
  if (!widget) {
    return [];
  }
  if (Array.isArray(widget)) {
    return widget.filter((item): item is WidgetPayload => Boolean(item) && typeof item === 'object');
  }
  if (typeof widget === 'object') {
    return [widget as WidgetPayload];
  }
  return [];
}

export function widgetTypeOf(widget: WidgetPayload) {
  return String(widget.type || '').replace('widget-', '');
}
