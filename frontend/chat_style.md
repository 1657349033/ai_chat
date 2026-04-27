# AI Agent 工具步骤渲染组件 - 设计与实现提示词

&#x20;

## 你的角色

你是一名资深前端工程师 + UI 设计师，正在为一个 Agent 类 AI 产品（Manus / Devin / Cursor 同类）重新设计**工具调用步骤的对话内渲染组件**。当前实现视觉冗余、信息密度低、缺乏层次，需要重做。

## 目标

实现一个 Vue 3（`<script setup>`）SFC 组件 `<AgentSteps>`，输入是后端流式返回的 `parts` 数组，渲染成接近 **Vercel AI Elements / Cursor / Claude.ai** 视觉品质的步骤面板。

## 输入数据格式（两种来源，统一抽象）

数据有两种来源，组件必须**同时兼容**：

**A. 历史会话回放**：后端返回的 message 对象里有 `parts: Event[]`，一次性给全。

**B. 实时事件流**：SSE / WebSocket 一条条推过来，每条是一个独立 `Event` 对象，前端累积进响应式数组。这也是数据库里的存储形式（每行一个 message，data 字段是单个 Event 的 JSON）。

**两种来源的事件 schema 完全一致**，组件统一接受 `events: Event[]`：

```
type Event =
  // 文本片段（仅出现在历史回放中，实时流通常没有）
  | { type: 'text', data: string }

  // 工具调用 —— id 可能不存在（例如 task 子代理）
  | {
      type: 'tool_call',
      id?: string,
      name: string,
      args: Record<string, any> & { raw?: string }
    }

  // 工具结果
  | {
      type: 'tool_result',
      id: string,
      name: string,
      status: 'done' | 'error' | 'running',
      content: string
    }

  // 系统级错误（API 400 等），不属于任何工具
  | { type: 'error', message: string }

```

### 关键约束（**必须严格处理，否则真实数据会爆**）

1. **配对依赖 id，不依赖位置**。实际数据里 `tool_call` 和 `tool_result` 之间可能隔着好几个并行调用。例如：call A → call B → call C → result A → result B → result C 是常态。**不能假设相邻**，必须建立 `id → result` 的 Map。
2. **没有** **`id`** **的 tool\_call 是独立步骤**。`task` 这种"分发给子代理"的调用通常没有 id，它本身就是一个完整步骤，**不要试图给它配 result**，永远显示为 done 状态。
3. **未匹配到 result 的 tool\_call 一律视为 running**。这是实时流式场景的核心：新到的 `tool_call` 立即渲染为运行中圆环，等对应 result 到达再切换为 done/error。
4. **`args.raw`** **需要预解析**。部分工具的整个 args 被字符串化进 `args.raw`，渲染前必须：
   ```
   const realArgs = args.raw
     ? (() => { try { return JSON.parse(args.raw) } catch { return { _raw: args.raw } } })()
     : args

   ```
5. **`error`** **事件独立渲染**，不进时间轴。作为红色横幅显示，不影响前后步骤的时间轴连续性。
6. **content 字段可能极长**（几万字符的 HTML / curl 输出），必须截断 + "展开全部"按钮，绝对不能直接渲染。

### task 工具的特殊处理（新增）

`task` 是子代理调用，`args.description` 是任务描述。展示时：

- 折叠态摘要：取 `description` 截断到 80 字符
- 徽章文字：**"子任务"**（区别于普通工具）
- 状态点用**紫色**而非灰/绿（视觉上标记这是 fan-out 出去的子流程）
- 没有 id，永远是 done 状态，不显示 chevron（无可展开内容）或展开后只显示完整 description

### error 事件的特殊处理（新增）

```
{ "type": "error", "message": "Error code: 400 - {'error': {'type': 'invalid_request_error', ...}}" }

```
### 其他工具
人工介入工具和搜索工具以及charts图表工具现在已经独立渲染，无需连接在时间轴上。

- 独立卡片，**不进时间轴**
- 左边框 2px 红，浅红背景，红色等宽字体
- 默认只显示 message 首行 + "展开"
- 出现 error 后**不要中断时间轴**——后续 tool\_call 可能继续到来

### name 到中文标签的映射（更新版）

```
const TOOL_LABEL: Record<string, string> = {
  execute: '执行',
  write_file: '写入',
  read_file: '读取',
  grep: '检索',
  browser_use: '浏览',
  search: '搜索',
  task: '子任务',     // 紫色徽章
  // 未知工具直接展示原名（小写、等宽字体）
}

```

## 行业参考（直接对标的视觉范式）

1. **Vercel AI Elements** **`<Tool>`** **组件**（首要参考）— `Collapsible` 折叠根容器 + 4 个子组件：`ToolHeader`（状态徽章 + 工具名 + 旋转 chevron）/ `ToolInput`（参数 JSON 高亮）/ `ToolOutput`（结果）。状态徽章用 `Badge` + 图标 + 标签色。
2. **Cursor Agent 面板** — 多步骤之间用**左侧时间轴竖线**串联，每步是一个折叠行，状态色仅用一个圆点（不重复用文字）。
3. **Claude.ai / Claude Code** — 步骤默认折叠且**视觉权重明显低于正文文字**（更小、更灰、更紧凑），让对话文本仍然是主角。
4. **Generative UI 原则**（Vercel 官方教程原话）— 通用的 Tool 调试面板"对开发者友好但对用户不友好"。已知工具类型应渲染**自定义富组件**（参考 Weather 卡片范式）；通用面板只是 fallback。

## 设计原则（按优先级排序）

### 1. 信息密度优先

- **折叠态单行**：状态点 · 工具类型徽章 · 命令/路径摘要 · 耗时/chevron。整行高度 ≤ 32px，左右仅留 8–12px padding。
- **不允许在折叠行右侧重复出现"已完成 / 已失败"文字**——状态点本身就承载了这个信息。
- 多个连续步骤共享一条**左侧 1px 时间轴竖线**，状态点叠在线上，视觉上是一个"思考片段"而不是三个独立横幅。

### 2. 视觉层级低于正文

- 步骤面板的字号、颜色、对比度必须**明显弱于** `text` 类型的正文。建议正文 14px / `text-foreground`，步骤 12–13px / `text-muted-foreground`。
- 步骤面板不应有强色背景，只用 1px border 或仅状态点带色。

### 3. 状态语义清晰但不喧宾夺主

- `running` → 灰色 1px 圆环 + 内部脉冲动画（**不要用大旋转 spinner**）
- `done` → 实心绿色小点（直径 6–8px，**不要用对勾图标**——太重）
- `error` → 实心红点 + 整个步骤的左边框变红色（错误必须显眼，但只通过边框，不要塞红色背景）
- 状态切换用 150ms 过渡

### 4. 折叠/展开策略

- 默认行为：`done` 状态**折叠**，`error` 状态**展开**，`running` 状态**展开（且实时追加输出）**
- **实时模式 (`liveMode=true`)**：最新的一个 running 步骤始终展开，且容器自动滚动到底；切换为 done 后自动收起
- 整个 message 渲染完毕后（`liveMode=false`），所有 `running` 自动收起为 `done`
- 用户手动展开/收起的状态记忆在组件内部 ref 中，**优先级高于自动策略**（手动展开后不要被自动收起策略覆盖）

### 5. 代码块的两类不同处理

- **输入参数（args）**：用 `language=json` 格式化，灰底（`bg-muted/50`），最大高 200px，超出滚动。如果 `args.command` 存在直接显示命令字符串；如果 `args.content` 是代码，按文件扩展名推断语言高亮。
- **执行输出（content）**：等宽字体，preserve `\n` 与 ANSI 颜色，自动识别 `<stderr>...</stderr>` 标签并染红，识别 `[Command failed/succeeded]` 尾行单独样式。最大高 320px，超出折叠并显示"展开全部 N 行"按钮。

## 折叠态摘要的智能提取（核心细节）

不同 `name` 显示不同摘要，**避免摘要全是冗长路径**：

工具名

折叠态摘要规则

示例

`execute`

取 `args.command`，单行截断到 60 字符

`cd /tmp && python3 check.py`

`write_file`

路径最后两段 + 文件大小（如能算出）

`daytona/check_url.py · 234 B`

`read_file`

路径最后两段

`skills/SKILL.md`

`browser_use`

URL 域名 + 动作

`example.com · click`

未知工具

`JSON.stringify(args).slice(0, 60)`

—

工具名到中文标签的映射（徽章上显示）：

```
const TOOL_LABEL = {
  execute: '执行',
  write_file: '写入',
  read_file: '读取',
  browser_use: '浏览',
  search: '搜索',
  // 未知工具直接展示原名（小写、等宽）
}

```

## 视觉规范

- **字体**：正文 `system-ui`；步骤区域强制等宽 `'JetBrains Mono', 'SF Mono', Menlo, monospace`。
- **配色**（CSS 变量，须支持深浅色）：
  - 时间轴线 / 边框：`color-mix(in oklch, currentColor 12%, transparent)`
  - 步骤背景：透明（不要白底卡片！）
  - 折叠 hover 态：`color-mix(in oklch, currentColor 4%, transparent)`
  - 状态色：`done` `#22c55e` · `error` `#ef4444` · `running` `currentColor/40`
- **圆角**：`6px`（不要用 `12px` 以上的大圆角，会显得幼稚）
- **间距**：步骤之间 0px（共享时间轴），步骤组与正文之间 `0.5rem`
- **chevron**：`lucide-vue-next` 的 `ChevronRight`，展开时 `rotate-90`，过渡 `150ms`

## 反例（绝对不要做的事）

❌ 每个步骤一个独立的卡片（白底 + 阴影 + 大圆角）\
❌ 折叠行右侧重复显示"已完成"文字（与左侧绿勾视觉冗余）\
❌ 用大号 emoji 或 24px 图标作为状态指示\
❌ 步骤面板背景比对话气泡更醒目\
❌ 把工具名直接当成英文展示在 UI 上（`write_file` → 应映射成"写入"）\
❌ 命令/输出代码块没有等宽字体\
❌ 输出超长时不截断（直接渲染几千行 HTML 卡死浏览器）\
❌ 在 `tool_result` 还没到达时显示"无输出"（应显示 running 状态）

## 技术栈要求

- Vue 3 `<script setup>` + TypeScript
- Tailwind CSS v3（如果项目用别的写法请告诉我）
- 代码高亮使用 `shiki`（最高质量）或 `highlight.js`（轻量）
- 图标使用 `lucide-vue-next`
- 不引入完整的 UI 库，只写这一个组件
- **Props**:&#x20;
  ```
  defineProps<{  events: Event[]              // 历史模式直接传 message.parts，实时模式传响应式累积数组  liveMode?: boolean           // 实时模式：最新 running 步骤自动展开 + 容器自动滚到底  defaultExpanded?: boolean    // 强制默认展开所有步骤（调试用）}>()

  ```
- **核心内部数据结构**：用 `computed` 把 `events` 转换成统一的 `Step[]`，配对逻辑必须基于 `id` 的 Map 查找，**不能用 index 配对**
- 单文件 `.vue`，scoped 样式
- 必须在浅色和深色模式下都好看

## 交付要求

1. 完整的 `AgentSteps.vue` 文件
2. 配套的 TypeScript 类型定义（`Part` / `TextPart` / `ToolCallPart` / `ToolResultPart` / `MergedToolStep`）
3. 一个最小的 `App.vue` 演示页，使用我提供的真实数据格式做静态演示（数据样本下面会给你）
4. 简短说明：你为什么这样设计每个关键决策（不超过 200 字）

***

## 测试用真实数据

```
{
  "parts": [
    { "type": "text", "data": "我来写个Python脚本访问这个URL看看返回什么内容。" },
    {
      "type": "tool_call",
      "id": "tool-1",
      "name": "write_file",
      "args": {
        "file_path": "/tmp/daytona/xxx/check_url.py",
        "content": "import requests\n\nurl = \"http://example.com\"\nresponse = requests.get(url)\nprint(response.status_code)"
      }
    },
    {
      "type": "tool_result",
      "id": "tool-1",
      "name": "write_file",
      "status": "done",
      "content": "Updated file /tmp/daytona/xxx/check_url.py"
    },
    {
      "type": "tool_call",
      "id": "tool-2",
      "name": "execute",
      "args": { "command": "python3 /tmp/daytona/xxx/check_url.py" }
    },
    {
      "type": "tool_result",
      "id": "tool-2",
      "name": "execute",
      "status": "error",
      "content": "<stderr>ModuleNotFoundError: No module named 'requests'</stderr>\n[Command failed with exit code 1]"
    },
    { "type": "text", "data": "先安装 requests 库：" },
    {
      "type": "tool_call",
      "id": "tool-3",
      "name": "execute",
      "args": { "command": "pip install requests -q && python3 /tmp/daytona/xxx/check_url.py" }
    },
    {
      "type": "tool_result",
      "id": "tool-3",
      "name": "execute",
      "status": "done",
      "content": "状态码: 200\n响应内容: <!doctype html>...(此处省略 5000 字符)"
    },
    { "type": "text", "data": "成功访问！这是江苏东蓝信息技术有限公司的官网。" }
  ]
}

```

请直接开始实现，不需要再确认需求。
