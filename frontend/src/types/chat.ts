export interface SSEEvent {
  type: string;
  data?: any;
  content?: string;
  id?: string;
  name?: string;
  args?: any;
  status?: 'ok' | 'error';
  conversation_id?: string;
  message?: string;
}

export interface StepEntry {
  el: HTMLElement;
  name: string;
}

export interface ChartData {
  id?: string;
  option: any;
}

export interface CitationItem {
  source_type?: string;
  url?: string;
  title?: string;
}

export interface ExportItem {
  suffix?: string;
  url?: string;
  filename?: string;
}

export interface InterruptionData {
  type?: 'confirm' | 'select' | 'multi_select' | 'input';
  title?: string;
  message?: string;
  options?: string[];
  placeholder?: string;
}
