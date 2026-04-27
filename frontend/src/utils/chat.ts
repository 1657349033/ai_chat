export const SOURCE_ICONS: Record<string, string> = {
  web: '🌐',
  pdf: '📄',
  markdown: '📝',
  word: '📃',
  excel: '📊',
  github: '🐙',
  zhihu: '💬',
  bilibili: '📺',
  document: '📁',
  txt: '📄'
};

export const FILE_ICONS: Record<string, string> = {
  pdf: '📄',
  doc: '📃',
  docx: '📃',
  xls: '📊',
  xlsx: '📊',
  ppt: '📽',
  pptx: '📽',
  zip: '📦',
  txt: '📄',
  default: '📎'
};

export const CMD_KEYWORDS = new Set([
  'python', 'python3', 'pip', 'pip3', 'node', 'npm', 'npx', 'yarn',
  'cd', 'ls', 'cat', 'echo', 'grep', 'find', 'sed', 'awk', 'curl', 'wget',
  'mkdir', 'rm', 'cp', 'mv', 'touch', 'chmod', 'chown', 'tar', 'unzip', 'zip',
  'git', 'docker', 'kubectl', 'bash', 'sh', 'source', 'export', 'env',
  'pytest', 'uvicorn', 'gunicorn', 'celery', 'redis-cli', 'psql', 'mysql',
]);

export function escapeHtml(s: any): string {
  if (s == null) return '';
  const d = document.createElement('div');
  d.textContent = String(s);
  return d.innerHTML;
}

export function parseArgs(args: any): any {
  if (typeof args === 'string') {
    try {
      return JSON.parse(args);
    } catch {
      return args;
    }
  }
  return args ?? {};
}

export function zhStatus(status: string): string {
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

export function toolLabel(name: string, args: any): string {
  if (!args || typeof args !== 'object') return name;
  const parsed = typeof args === 'string' ? parseArgs(args) : args;
  switch (name) {
    case 'web_search':
      return `搜索 ${parsed.query || ''}`;
    case 'baidu_search':
      return `搜索 ${parsed.query || ''}`;
    case 'write_todos':
      return '更新待办列表';
    case 'web_fetch':
      return `读取 ${(parsed.url || '').replace(/^https?:\/\//, '')}`;
    case 'read_file':
      return `读取 ${parsed.path || parsed.file_path || ''}`;
    case 'write_file':
      return `写入 ${parsed.path || parsed.file_path || ''}`;
    case 'edit_file':
      return `编辑 ${parsed.path || parsed.file_path || ''}`;
    case 'ls':
      return `浏览 ${parsed.path || '/'}`;
    case 'execute':
      return `执行 ${(parsed.command || '').slice(0, 60)}`;
    case 'task':
      return `子任务: ${parsed.description || (parsed.prompt || '').slice(0, 50)}`;
    case 'widget_tool':
      return '推送组件';
    case 'human_interrupt':
      return `等待确认: ${parsed.title || ''}`;
    default:
      return name;
  }
}

interface Token {
  kind: string;
  text: string;
}

export function tokenizeShell(cmd: string): Token[] {
  const result: Token[] = [];
  let i = 0, isFirst = true, afterPipe = false;
  while (i < cmd.length) {
    if (/\s/.test(cmd[i])) {
      let w = '';
      while (i < cmd.length && /\s/.test(cmd[i])) w += cmd[i++];
      result.push({ kind: 'ws', text: w });
      continue;
    }
    if (cmd[i] === '"' || cmd[i] === "'") {
      const q = cmd[i];
      let s = q;
      i++;
      while (i < cmd.length && cmd[i] !== q) {
        if (cmd[i] === '\\') { s += cmd[i++]; }
        s += cmd[i++];
      }
      s += (cmd[i] || '');
      i++;
      result.push({ kind: 'str', text: s });
      continue;
    }
    if (/[|&;<>]/.test(cmd[i])) {
      let op = cmd[i++];
      if (i < cmd.length && /[|&>]/.test(cmd[i])) op += cmd[i++];
      result.push({ kind: 'op', text: op });
      afterPipe = true;
      isFirst = false;
      continue;
    }
    let tok = '';
    while (i < cmd.length && !/[\s"'|&;<>]/.test(cmd[i])) tok += cmd[i++];
    if (isFirst || afterPipe) {
      result.push({ kind: 'cmd', text: tok });
      isFirst = false;
      afterPipe = false;
    } else if (/^--?[a-zA-Z]/.test(tok)) {
      result.push({ kind: 'flag', text: tok });
    } else if (/^[./~]/.test(tok) || tok.includes('/')) {
      result.push({ kind: 'path', text: tok });
    } else if (/^\d+(\.\d+)?$/.test(tok)) {
      result.push({ kind: 'num', text: tok });
    } else {
      result.push({ kind: 'arg', text: tok });
    }
  }
  return result;
}

export function highlightCmd(raw: string): string {
  return tokenizeShell(raw).map(({ kind, text }) => {
    const s = escapeHtml(text);
    switch (kind) {
      case 'cmd':
        return `<span class="tok-cmd">${s}</span>`;
      case 'flag':
        return `<span class="tok-flag">${s}</span>`;
      case 'path':
        return `<span class="tok-path">${s}</span>`;
      case 'str':
        return `<span class="tok-str">${s}</span>`;
      case 'num':
        return `<span class="tok-num">${s}</span>`;
      case 'op':
        return `<span class="tok-op">${s}</span>`;
      default:
        return `<span class="tok-arg">${s}</span>`;
    }
  }).join('');
}
