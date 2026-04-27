<template>
  <div class="app-container">
    <div class="chat-container">
      <div class="chat-sidebar">
        <div class="sidebar-header">
          <div class="logo">D</div>
          <h3>会话列表</h3>
          <button type="button" class="new-chat-btn" @click="handleNewConversation">
            <span style="margin-right:6px">+</span>
            新建会话
          </button>
        </div>

        <div class="conversation-list">
          <div
              v-for="conv in conversationStore.conversations"
              :key="conv.id"
              :class="['conversation-item', { active: conversationStore.currentConversation?.id === conv.id }]"
              @click="handleSelectConversation(conv)"
          >
            <span class="conv-icon">💬</span>
            <span class="conversation-name">{{ conv.name || conv.title || '新会话' }}</span>
            <div class="more-menu">
              <button class="more-btn" @click.stop="showMoreMenu(conv, $event)">⋮</button>
              <div v-if="showingMoreMenu === conv.id" class="more-dropdown">
                <button class="more-item" @click.stop="handleRenameConversation(conv)">✏️ 重命名</button>
                <button class="more-item danger" @click.stop="handleDeleteConversation(conv.id)">🗑️ 删除</button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="chat-main">
        <div class="chat-messages" ref="messagesContainer" :class="{ switching: isSwitching }">

          <!-- 骨架屏 -->
          <div v-if="isLoadingMessages" class="messages-skeleton">
            <div class="skeleton-header">
              <div class="skeleton-dot"></div>
              <div class="skeleton-dot" style="animation-delay:.2s"></div>
              <div class="skeleton-dot" style="animation-delay:.4s"></div>
              <span class="skeleton-header-text">正在加载会话...</span>
            </div>
          </div>

          <!-- 正常内容 -->
          <template v-else>
            <div v-if="messages.length === 0" class="empty-state">
              <div class="empty-icon-wrapper">
                <div class="empty-logo">D</div>
              </div>
              <h3>欢迎启用启源智能助手</h3>
              <p>请输入您的问题开始对话</p>
            </div>

            <template v-for="(msg, index) in messages" :key="index">
              <!-- 用户/助手消息 -->
              <div :class="['message', msg.sender]" v-if="msg.type !== 'interrupt'">
                <div class="message-content">

                  <!-- loading -->
                  <div v-if="msg.isLoading" class="message-bubble message-bubble-loading">
                    <div class="loading-dots"><span></span><span></span><span></span></div>
                  </div>

                  <!-- 正常内容 -->
                  <div v-else class="message-bubble">
                    <template v-if="msg.blocks && msg.blocks.length > 0">
                      <template v-for="(block, blockIdx) in msg.blocks" :key="blockIdx">

                        <!-- 文本块 -->
                        <div v-if="block.type === 'text'" v-html="renderMarkdown(block.data)"></div>

                        <!-- 思考块 -->
                        <div v-else-if="block.type === 'thinking'" class="thinking-block">
                          <div class="thinking-header" @click="toggleBlockCollapsed(msg.id || index, blockIdx)">
                            <span class="thinking-icon">⏱</span>
                            <span class="thinking-title">思考过程</span>
                            <span class="thinking-toggle">{{
                                getBlockCollapsed(msg.id || index, blockIdx) ? '展开' : '收起'
                              }}</span>
                          </div>
                          <div v-show="!getBlockCollapsed(msg.id || index, blockIdx)" class="thinking-body">
                            {{ block.data }}
                          </div>
                        </div>

                        <!-- 工具块（包含 call 和 result） -->
                        <div v-else-if="block.type === 'tool'" class="tool-block">
                          <div class="step-line">
                            <div :class="['step-icon', block.status]"></div>
                            <div class="step-main">
                              <div class="step-label">
                                <span class="tool-tag">{{ getToolTag(block.name) }}</span>
                                <span class="tool-name">{{ block.label || block.name }}</span>
                                <span v-if="block.statusText" :class="['tool-status-text', block.status]">{{ block.statusText }}</span>
                              </div>
                              <!-- Execute command code block -->
                              <div v-if="block.name === 'execute'" class="step-body">
                                <pre class="command-code"><code>{{ parseArgs(block.args).command || '' }}</code></pre>
                              </div>
                              <div v-if="block.todos?.length" class="step-body todo-widget">
                                <div v-for="todo in block.todos" :key="todo.id" class="todo-item">
                                  <span :class="['todo-dot', todo.status]"></span>
                                  <div class="todo-copy">
                                    <div class="todo-title">{{ todo.content }}</div>
                                    <div v-if="todo.description" class="todo-desc">{{ todo.description }}</div>
                                  </div>
                                  <span :class="['todo-status', todo.status]">{{ getTodoStatusLabel(todo.status) }}</span>
                                </div>
                              </div>
                              <div v-if="block.widget" class="step-body">
                                <!-- search 单独处理，其他 widget 走 ToolWidget -->
                                <div v-if="block.widget.type === 'widget-search'" class="search-widget">
                                  <div v-for="(item, i) in block.widget.data" :key="i" class="search-item">
                                    <div class="search-item-title">
                                      <span class="search-item-icon">🔗</span>
                                      <a :href="item.url" target="_blank">{{ item.title }}</a>
                                    </div>
                                    <div class="search-item-content">{{ item.content }}</div>
                                  </div>
                                </div>
                                <!-- chart / html / 其他 widget 统一走 ToolWidget -->
                                <div v-else class="chart-widget">
                                  <ToolWidget :widget="block.widget" />
                                </div>
                              </div>
                            </div>
                          </div>
                        </div>

                      </template>
                    </template>

                    <!-- 旧格式兼容 -->
                    <template v-else>
                      <div v-if="msg.thinking" class="thinking-block">
                        <div class="thinking-header" @click="toggleMessageCollapsed(msg.id || index)">
                          <span class="thinking-icon">⏱</span>
                          <span class="thinking-title">思考过程</span>
                          <span class="thinking-toggle">{{
                              getMessageCollapsed(msg.id || index) ? '展开' : '收起'
                            }}</span>
                        </div>
                        <div v-show="!getMessageCollapsed(msg.id || index)" class="thinking-body">
                          {{ msg.thinking }}
                        </div>
                      </div>
                      <div v-html="renderMarkdown(msg.content)"></div>
                    </template>
                  </div>

                  <div class="message-time">{{ formatTime(msg.created_at) }}</div>
                </div>
              </div>

              <!-- 中断消息 -->
              <InterruptCard
                  v-if="msg.type === 'interrupt'"
                  :interrupt-data="msg.interrupt_data"
                  :answered="msg.answered"
                  :selected-option="msg.selectedOption"
                  @reply="(val) => handleInterruptReply(val, index)"
              />
            </template>
          </template>
        </div>

        <div class="chat-input-area">
          <div class="input-wrapper">
            <textarea
                v-model="inputMessage"
                placeholder="请输入您的问题..."
                :rows="3"
                :disabled="isTyping || isInterrupted"
                @keydown.ctrl.enter="handleSend"
                class="chat-input"
            />
            <div class="input-actions">
              <div class="input-actions-right">
                <button
                    type="button"
                    class="send-btn"
                    :disabled="isTyping || isInterrupted || !inputMessage.trim()"
                    @click="handleSend"
                >
                  <span>↑</span>
                  {{ isInterrupted ? '请先处理上方提示' : '发送' }}
                </button>
              </div>
            </div>
          </div>
          <div v-if="isInterrupted" class="interrupt-hint">
            ⚠️ 请处理上方提示后继续对话
          </div>
        </div>
      </div>
    </div>

    <!-- 重命名模态框 -->
    <div v-if="renameModalVisible" class="modal-overlay" @click.self="renameModalVisible = false">
      <div class="modal-content">
        <div class="modal-header">
          <h3>重命名会话</h3>
          <button class="modal-close" @click="renameModalVisible = false">×</button>
        </div>
        <div class="modal-body">
          <input type="text" v-model="renameInput" placeholder="请输入新名称" class="modal-input" />
        </div>
        <div class="modal-footer">
          <button class="modal-btn" @click="renameModalVisible = false">取消</button>
          <button class="modal-btn primary" @click="handleConfirmRename">确定</button>
        </div>
      </div>
    </div>

    <!-- 删除确认模态框 -->
    <div v-if="deleteModalVisible" class="modal-overlay" @click.self="deleteModalVisible = false">
      <div class="modal-content">
        <div class="modal-header">
          <h3>确认删除</h3>
          <button class="modal-close" @click="deleteModalVisible = false">×</button>
        </div>
        <div class="modal-body">
          <p>确定要删除这个会话吗？</p>
        </div>
        <div class="modal-footer">
          <button class="modal-btn" @click="deleteModalVisible = false">取消</button>
          <button class="modal-btn danger" @click="confirmDeleteConversation">删除</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, watch, onUpdated } from 'vue'
import { marked } from 'marked'
import hljs from 'highlight.js'
import 'highlight.js/styles/github.css'
import { useConversationStore } from '@/stores/conversation'
import InterruptCard from './InterruptCard.vue'
import ToolWidget from '@/components/chat/ToolWidget.vue'  // ← 改为 ToolWidget

const conversationStore = useConversationStore()
const messagesContainer = ref(null)
const inputMessage = ref('')
const isTyping = ref(false)
const isInterrupted = ref(false)
const currentInterruptConvId = ref(null)
const renameModalVisible = ref(false)
const renameInput = ref('')
const renamingConversation = ref(null)
const deleteModalVisible = ref(false)
const deletingConversationId = ref(null)
const messages = ref([])
const messageCollapsedStates = ref({})
const blockCollapsedStates = ref({})
const isSwitching = ref(false)
const isLoadingMessages = ref(false)
const showingMoreMenu = ref(null)

// 工具函数
const getMessageCollapsed = (id) => messageCollapsedStates.value[id] !== false
const toggleMessageCollapsed = (id) => {
  messageCollapsedStates.value[id] = !getMessageCollapsed(id)
}

const getBlockCollapsed = (msgId, blockIdx) => {
  const key = `${msgId}-${blockIdx}`
  return blockCollapsedStates.value[key] !== false
}

const toggleBlockCollapsed = (msgId, blockIdx) => {
  const key = `${msgId}-${blockIdx}`
  blockCollapsedStates.value[key] = !getBlockCollapsed(msgId, blockIdx)
}

const renderMarkdown = (content) => marked.parse(content || '', { breaks: true, gfm: true })

const highlightCode = () => {
  nextTick(() => {
    document.querySelectorAll('pre code').forEach(block => {
      if (!block.classList.contains('hljs')) {
        try { hljs.highlightElement(block) } catch (e) {}
      }
    })
  })
}

watch(messages, () => highlightCode(), { deep: true })
onUpdated(() => highlightCode())

const formatTime = (time) => {
  if (!time) return ''
  return new Date(time).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

document.addEventListener('click', () => { showingMoreMenu.value = null })

const showMoreMenu = (conv, e) => {
  e.stopPropagation()
  showingMoreMenu.value = showingMoreMenu.value === conv.id ? null : conv.id
}

// 会话管理
const handleNewConversation = async () => {
  try {
    await conversationStore.createConversation()
    messages.value = []
    isInterrupted.value = false
    currentInterruptConvId.value = null
  } catch (e) {
    console.error('创建会话失败:', e)
  }
}

const handleSelectConversation = async (conv) => {
  if (conversationStore.currentConversation?.id === conv.id) return
  isSwitching.value = true
  await new Promise(r => setTimeout(r, 200))
  conversationStore.setCurrentConversation(conv)
  isInterrupted.value = false
  currentInterruptConvId.value = null
  messages.value = []
  isSwitching.value = false
  isLoadingMessages.value = true
  try {
    await conversationStore.fetchMessages(conv.id)
    messages.value = normalizeMessages(conversationStore.messages)
    const lastInterrupt = [...messages.value].reverse().find(msg => msg.type === 'interrupt' && !msg.answered)
    if (lastInterrupt) {
      isInterrupted.value = true
      currentInterruptConvId.value = conv.id
    }
  } catch (e) {
    console.error('获取消息失败:', e)
  } finally {
    isLoadingMessages.value = false
    await nextTick()
    scrollToBottom()
  }
}

const handleDeleteConversation = (id) => {
  deletingConversationId.value = id
  deleteModalVisible.value = true
}

const confirmDeleteConversation = async () => {
  try {
    await conversationStore.deleteConversation(deletingConversationId.value)
    deleteModalVisible.value = false
  } catch (e) {
    console.error(e)
  }
}

const handleRenameConversation = (conv) => {
  renamingConversation.value = conv
  renameInput.value = conv.name || conv.title || ''
  renameModalVisible.value = true
  showingMoreMenu.value = null
}

const handleConfirmRename = async () => {
  if (!renameInput.value.trim()) return
  try {
    await conversationStore.updateConversationName(renamingConversation.value.id, renameInput.value)
    renameModalVisible.value = false
  } catch (e) {
    console.error(e)
  }
}

// 工具标签
const getToolTag = (name) => {
  switch (name) {
    case 'web_search':
    case 'baidu_search':
    case 'tavily_search':
      return '搜索'
    case 'read_file':
    case 'write_file':
    case 'edit_file':
    case 'ls':
      return '文件'
    case 'execute':
      return '执行'
    case 'widget_tool':
      return '组件'
    case 'human_interrupt':
      return '确认'
    default:
      return '工具'
  }
}

const getToolLabel = (name, args) => {
  if (!args || typeof args !== 'object') return name
  const parsed = typeof args === 'string' ? parseArgs(args) : args
  switch (name) {
    case 'web_search':
    case 'baidu_search':
    case 'tavily_search':
      return `搜索 ${parsed.query || ''}`
    case 'write_todos':
      return '更新待办列表'
    case 'web_fetch':
      return `读取 ${(parsed.url || '').replace(/^https?:\/\//, '')}`
    case 'read_file':
      return `读取 ${parsed.path || parsed.file_path || ''}`
    case 'write_file':
      return `写入 ${parsed.path || parsed.file_path || ''}`
    case 'edit_file':
      return `编辑 ${parsed.path || parsed.file_path || ''}`
    case 'ls':
      return `浏览 ${parsed.path || '/'}`
    case 'execute':
      return `执行 ${(parsed.command || '').slice(0, 60)}`
    case 'task':
      return `子任务: ${parsed.description || (parsed.prompt || '').slice(0, 50)}`
    case 'widget_tool':
      return '推送组件'
    case 'human_interrupt':
      return `等待确认: ${parsed.title || ''}`
    default:
      return name
  }
}

const normalizeToolName = (name) => {
  if (['search', 'web_search', 'baidu_search', 'tavily_search'].includes(name)) {
    return 'web_search'
  }
  return name
}

const parseArgs = (args) => {
  if (typeof args === 'string') {
    try { return JSON.parse(args) } catch { return args }
  }
  return args ?? {}
}

const getTodoStatusLabel = (status) => {
  switch (status) {
    case 'in_progress': return '进行中'
    case 'completed': return '已完成'
    default: return '待处理'
  }
}

const getToolStatusLabel = (status) => {
  switch (status) {
    case 'done': return '已完成'
    case 'error': return '失败'
    default: return '执行中'
  }
}

const normalizeInterruptData = (data = {}) => ({
  ...data,
  widget_type: data.widget_type || data.type,
  message: data.message || data.description || ''
})

const createToolBlock = (toolCall = {}) => {
  const status = 'running'
  const normalizedName = normalizeToolName(toolCall.name || 'tool')
  return {
    type: 'tool',
    id: toolCall.id || '',
    name: normalizedName,
    rawName: toolCall.name || 'tool',
    args: toolCall.args ?? {},
    label: getToolLabel(toolCall.name, toolCall.args),
    status,
    statusText: getToolStatusLabel(status),
    widget: null,
    todos: toolCall.name === 'write_todos' ? (parseArgs(toolCall.args)?.todos || []) : []
  }
}

const getToolResultWidget = (toolName, data) => {
  if (!data || typeof data !== 'object') return null
  // widget-search / widget-chart / widget-html 及后续扩展类型统一支持
  if (data.type?.startsWith('widget-')) return data
  if (toolName === 'widget_tool' && data.type) return data
  return null
}

const applyAssistantPart = (msg, part, toolsById = {}) => {
  switch (part.type) {
    case 'text': {
      const lastBlock = msg.blocks[msg.blocks.length - 1]
      if (lastBlock && lastBlock.type === 'text') {
        lastBlock.data += part.data || ''
      } else {
        msg.blocks.push({ type: 'text', data: part.data || '' })
      }
      break
    }

    case 'thinking': {
      const lastThinkingBlock = [...msg.blocks].reverse().find(b => b.type === 'thinking')
      if (lastThinkingBlock) {
        lastThinkingBlock.data += part.data || ''
      } else {
        msg.blocks.push({ type: 'thinking', data: part.data || '' })
      }
      break
    }

    case 'tool_call': {
      const toolBlock = createToolBlock(part)
      msg.blocks.push(toolBlock)
      if (toolBlock.id) toolsById[toolBlock.id] = toolBlock
      break
    }

    case 'tool_result': {
      const resultId = part.id || ''
      const existingTool = (resultId && toolsById[resultId]) || msg.blocks.find(b => b.type === 'tool' && b.id === resultId)
      if (!existingTool) break
      existingTool.status = part.status === 'error' ? 'error' : 'done'
      existingTool.statusText = getToolStatusLabel(existingTool.status)
      const widget = getToolResultWidget(part.name, part.data)
      if (widget) existingTool.widget = widget
      break
    }

    case 'error':
      msg.blocks.push({ type: 'text', data: `❌ 错误：${part.message || '未知错误'}` })
      break
  }
}

const normalizeHistoryMessage = (msg) => {
  if (msg.sender !== 'assistant') return msg
  const parts = Array.isArray(msg.parts) ? msg.parts : []
  if (!parts.length) return { ...msg, blocks: msg.blocks || [], isLoading: false }
  const normalized = { ...msg, blocks: [], isLoading: false }
  const toolsById = {}
  parts.forEach((part) => {
    if (part.type === 'interruption') return
    applyAssistantPart(normalized, part, toolsById)
  })
  return normalized
}

const normalizeMessages = (items = []) => {
  const normalized = []
  items.forEach((msg) => {
    normalized.push(normalizeHistoryMessage(msg))
    if (msg.sender === 'assistant' && Array.isArray(msg.parts)) {
      msg.parts.forEach((part, partIndex) => {
        if (part.type === 'interruption') {
          normalized.push({
            id: `${msg.id}-interrupt-${partIndex}`,
            type: 'interrupt',
            sender: 'assistant',
            created_at: msg.created_at,
            interrupt_data: normalizeInterruptData(part.data),
            answered: Boolean(part.data?.selected),
            selectedOption: part.data?.selected ?? null
          })
        }
      })
    }
  })
  return normalized
}

// 发送消息
const handleSend = async () => {
  if (!inputMessage.value.trim() || isTyping.value || isInterrupted.value) return
  const query = inputMessage.value
  inputMessage.value = ''
  messages.value.push({ content: query, sender: 'user', created_at: new Date().toISOString() })
  scrollToBottom()
  await doSend(query)
}

const handleInterruptReply = async (option, msgIndex) => {
  const msg = messages.value[msgIndex]
  if (msg && msg.type === 'interrupt') {
    messages.value[msgIndex] = { ...msg, answered: true, selectedOption: option }
  }
  isInterrupted.value = false
  messages.value.push({ content: option, sender: 'user', created_at: new Date().toISOString() })
  scrollToBottom()
  await doSend(option, currentInterruptConvId.value)
}

// 核心流处理
const doSend = async (query, convId = null) => {
  isTyping.value = true
  const assistantMsgId = Date.now()

  try {
    if (!conversationStore.currentConversation) {
      await conversationStore.createConversation()
    }
    const currentConvId = convId || conversationStore.currentConversation?.id

    messages.value.push({
      id: assistantMsgId,
      content: '',
      sender: 'assistant',
      created_at: new Date().toISOString(),
      blocks: [],
      isLoading: true,
    })
    scrollToBottom()

    const requestBody = { query, conversation_id: currentConvId }
    const response = await fetch('/api/chat/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${localStorage.getItem('token')}`,
      },
      body: JSON.stringify(requestBody),
    })

    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    if (!response.body) throw new Error('ReadableStream not supported')

    const reader = response.body.getReader()
    const decoder = new TextDecoder('utf-8')
    let buffer = ''
    const toolsById = {}

    const updateMsg = (updater) => {
      const idx = messages.value.findIndex(m => m.id === assistantMsgId)
      if (idx === -1) return
      const updated = { ...messages.value[idx] }
      if (!Array.isArray(updated.blocks)) updated.blocks = []
      updater(updated)
      messages.value[idx] = updated
    }

    const handleEvent = (raw) => {
      if (!raw.startsWith('data:')) return
      const jsonStr = raw.slice(5).trim()
      if (!jsonStr) return
      let parsed
      try { parsed = JSON.parse(jsonStr) } catch { return }

      if (parsed.type === 'interruption') {
        messages.value.push({
          id: `interrupt-${Date.now()}`,
          type: 'interrupt',
          sender: 'assistant',
          created_at: new Date().toISOString(),
          interrupt_data: normalizeInterruptData(parsed.data),
          answered: false,
          selectedOption: null
        })
        isInterrupted.value = true
        currentInterruptConvId.value = parsed.conversation_id
        nextTick().then(() => scrollToBottom())
        return
      }

      updateMsg(msg => {
        msg.isLoading = false
        applyAssistantPart(msg, parsed, toolsById)
      })
      nextTick().then(() => scrollToBottom())
    }

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const parts = buffer.split('\n\n')
      buffer = parts.pop() ?? ''
      for (const part of parts) {
        if (part.trim()) handleEvent(part.trim())
      }
    }
    if (buffer.trim()) handleEvent(buffer.trim())

  } catch (error) {
    console.error('发送消息失败:', error)
  } finally {
    isTyping.value = false
    const idx = messages.value.findIndex(m => m.id === assistantMsgId)
    if (idx !== -1) {
      const msg = messages.value[idx]
      const hasContent = msg.blocks && msg.blocks.length > 0
      if (!hasContent && !isInterrupted.value) {
        messages.value.splice(idx, 1)
      } else {
        messages.value[idx] = { ...msg, isLoading: false }
      }
    }
    scrollToBottom()
  }
}

onMounted(async () => {
  try {
    await conversationStore.fetchConversations()
    if (conversationStore.currentConversation?.id) {
      await conversationStore.fetchMessages(conversationStore.currentConversation.id)
      messages.value = normalizeMessages(conversationStore.messages)
      const lastInterrupt = [...messages.value].reverse().find(msg => msg.type === 'interrupt' && !msg.answered)
      if (lastInterrupt) {
        isInterrupted.value = true
        currentInterruptConvId.value = conversationStore.currentConversation.id
      }
      await nextTick()
      scrollToBottom()
    }
  } catch (e) {
    console.error('初始化失败:', e)
  }
})
</script>

<style scoped>
@import '@/styles/global.css';

.app-container {
  width: 100%;
  height: 100vh;
}

.chat-container {
  display: flex;
  gap: 16px;
  height: 100vh;
  padding: 16px;
  box-sizing: border-box;
}

/* 侧栏 */
.chat-sidebar {
  width: 260px;
  background: var(--surface);
  border-radius: 12px;
  padding: 16px;
  display: flex;
  flex-direction: column;
  border: 1px solid var(--border);
  flex-shrink: 0;
}

.sidebar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  gap: 10px;
  flex-wrap: wrap;
}

.sidebar-header h3 {
  color: var(--text);
  margin: 0;
  font-size: 15px;
  font-weight: 600;
}

.sidebar-header .logo {
  width: 28px; height: 28px; border-radius: 8px;
  background: var(--accent); display: flex;
  align-items: center; justify-content: center;
  font-size: 14px; font-weight: 600; color: #fff;
}

.new-chat-btn {
  background: var(--accent);
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 13px;
  padding: 8px 16px;
  cursor: pointer;
  transition: all .15s;
}

.new-chat-btn:hover { opacity: .85; }

.conversation-list {
  flex: 1;
  overflow-y: auto;
}

.conversation-item {
  padding: 11px 12px;
  border-radius: 10px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 4px;
  transition: all .15s ease;
  background: transparent;
  border: 1px solid transparent;
  position: relative;
}

.conversation-item:hover { background: var(--surface-2); }
.conversation-item.active { background: var(--accent-bg); border-color: var(--accent-border); }
.conv-icon { font-size: 16px; }

.conversation-name {
  flex: 1;
  color: var(--text);
  font-size: 14px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.more-menu { position: relative; }

.more-btn {
  background: none;
  border: none;
  color: var(--text-3);
  font-size: 18px;
  cursor: pointer;
  padding: 4px;
  border-radius: 4px;
  opacity: 0;
  transition: opacity .15s;
}

.conversation-item:hover .more-btn { opacity: 1; }

.more-dropdown {
  position: absolute;
  right: 0;
  top: 100%;
  margin-top: 4px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0,0,0,.15);
  z-index: 100;
  min-width: 120px;
}

.more-item {
  display: block;
  width: 100%;
  padding: 8px 14px;
  text-align: left;
  background: none;
  border: none;
  color: var(--text);
  font-size: 13px;
  cursor: pointer;
  transition: background .15s;
}

.more-item:hover { background: var(--surface-2); }
.more-item.danger { color: var(--red); }

/* 主区域 */
.chat-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  background: var(--surface);
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid var(--border);
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px 28px;
  transition: opacity .2s ease, transform .2s ease;
}

.chat-messages.switching {
  opacity: 0;
  transform: translateY(6px);
}

/* 骨架屏 */
.messages-skeleton { padding: 4px 0; }

.skeleton-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 32px;
  padding: 10px 14px;
  background: var(--surface-2);
  border-radius: 8px;
  border: 1px solid var(--border);
}

.skeleton-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent);
  opacity: 0.35;
  animation: dotPulse 1.2s ease-in-out infinite;
}

.skeleton-header-text {
  font-size: 12px;
  color: var(--text-3);
  letter-spacing: .3px;
  margin-left: 2px;
}

@keyframes dotPulse {
  0%, 100% { opacity: 0.2; transform: scale(1); }
  50% { opacity: 0.9; transform: scale(1.4); }
}

/* 空状态 */
.empty-state { text-align: center; padding: 100px 20px; }

.empty-icon-wrapper {
  width: 80px;
  height: 80px;
  background: var(--accent);
  border-radius: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 20px;
}

.empty-logo { font-size: 32px; font-weight: 700; color: #fff; }

.empty-state h3 { color: var(--text); margin-bottom: 8px; font-size: 18px; font-weight: 600; }
.empty-state p { color: var(--text-2); font-size: 14px; }

/* 消息 */
.message {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
  animation: fadeInUp .3s ease-out;
}

@keyframes fadeInUp {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

.message.user { flex-direction: row-reverse; }
.message.user .message-content { align-items: flex-end; }

.message.user .message-bubble {
  background: var(--surface-2);
  color: var(--text);
  border: 1px solid var(--border);
  border-radius: 18px 6px 18px 18px;
}

.message.assistant .message-bubble {
  background: transparent;
  color: var(--text);
  border-radius: 6px 18px 18px 18px;
}

.message-content {
  min-width: 0;
  max-width: calc(100% - 52px);
  display: flex;
  flex-direction: column;
}

.message-bubble-loading {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 12px 20px;
  min-width: 64px;
}

.message-bubble:not(.message-bubble-loading) {
  display: inline-block;
  width: auto;
  max-width: 100%;
  padding: 0;
  line-height: 1.7;
  font-size: 14px;
  word-break: break-word;
}

.message-bubble :deep(p) { margin: 0 0 10px 0; }
.message-bubble :deep(p:last-child) { margin-bottom: 0; }

.message-bubble :deep(code) {
  background: var(--surface-3);
  padding: 3px 8px;
  border-radius: 6px;
  font-size: 13px;
  color: var(--accent);
  font-weight: 500;
}

.message-bubble :deep(pre) {
  background: var(--surface);
  padding: 16px;
  border-radius: 12px;
  overflow-x: auto;
  margin: 14px 0;
  border: 1px solid var(--border);
}

.message-bubble :deep(pre code) { background: transparent; padding: 0; font-weight: 400; color: var(--text); }
.message-bubble :deep(ul), .message-bubble :deep(ol) { padding-left: 24px; margin: 10px 0; }
.message-bubble :deep(li) { margin: 6px 0; }

.message-time { font-size: 12px; color: var(--text-3); margin-top: 8px; padding: 0 4px; }

/* 工具块 */
.tool-block { margin-bottom: 12px; }

.step-line { display: flex; gap: 12px; align-items: flex-start; }

.step-icon {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  flex-shrink: 0;
  margin-top: 2px;
  border: 2px solid var(--border-strong);
  background: var(--surface);
  position: relative;
}

.step-icon.running { border-color: var(--accent); background: var(--accent); }
.step-icon.running::after {
  content: '';
  position: absolute;
  top: 50%; left: 50%;
  transform: translate(-50%, -50%);
  width: 8px; height: 8px;
  background: #fff;
  border-radius: 50%;
  animation: pulse 1.5s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 0.5; }
  50% { opacity: 1; }
}

.step-icon.done { border-color: #52c41a; background: #52c41a; }
.step-icon.done::after {
  content: '✓';
  position: absolute;
  top: 50%; left: 50%;
  transform: translate(-50%, -50%);
  font-size: 10px; color: #fff; font-weight: bold;
}

.step-icon.error { border-color: #ff4d4f; background: #ff4d4f; }
.step-icon.error::after {
  content: '✕';
  position: absolute;
  top: 50%; left: 50%;
  transform: translate(-50%, -50%);
  font-size: 10px; color: #fff; font-weight: bold;
}

.step-main { flex: 1; min-width: 0; }

.step-label { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }

.tool-tag {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 2px 8px;
  font-size: 11px;
  font-weight: 600;
  border-radius: 4px;
  background: var(--surface-2);
  color: var(--text-2);
  border: 1px solid var(--border);
}

.tool-name { font-size: 14px; font-weight: 500; color: var(--text); }
.step-body { margin-left: 4px; }

/* 搜索 widget */
.search-widget {
  background: var(--surface-2);
  border-radius: 8px;
  padding: 12px;
  border: 1px solid var(--border);
}

.search-item {
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border);
}

.search-item:last-child { margin-bottom: 0; padding-bottom: 0; border-bottom: none; }

.search-item-title { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
.search-item-icon { font-size: 14px; }

.search-item-title a {
  font-size: 14px;
  font-weight: 500;
  color: var(--accent);
  text-decoration: none;
}

.search-item-title a:hover { text-decoration: underline; }

.search-item-content {
  font-size: 13px;
  color: var(--text-2);
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* 图表 widget */
.chart-widget {
  background: var(--surface-2);
  border-radius: 8px;
  padding: 16px;
  border: 1px solid var(--border);
}

.tool-status-text { margin-left: auto; font-size: 12px; color: var(--text-3); }
.tool-status-text.running { color: var(--accent); }
.tool-status-text.done { color: #52c41a; }
.tool-status-text.error { color: #ff4d4f; }

/* Command code block */
.command-code {
  background: var(--surface);
  padding: 16px;
  border-radius: 12px;
  overflow-x: auto;
  margin: 0;
  border: 1px solid var(--border);
  font-family: 'Courier New', Courier, monospace;
}

.command-code code {
  background: transparent;
  padding: 0;
  font-weight: 400;
  color: var(--text);
  font-size: 13px;
  line-height: 1.5;
}

/* Connecting lines between steps */
.tool-block {
  margin-bottom: 12px;
  position: relative;
}

.step-line {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  position: relative;
  z-index: 1;
}

.tool-block + .tool-block::before {
  content: '';
  position: absolute;
  left: 9px;
  top: -12px;
  bottom: 0;
  width: 2px;
  background: var(--border);
  z-index: 0;
}

/* todo widget */
.todo-widget { display: grid; gap: 10px; margin-bottom: 10px; }

.todo-item {
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: 10px;
  align-items: start;
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--surface-2);
  border: 1px solid var(--border);
}

.todo-dot { width: 10px; height: 10px; border-radius: 999px; margin-top: 5px; background: var(--text-3); }
.todo-dot.pending { background: #94a3b8; }
.todo-dot.in_progress { background: #f59e0b; }
.todo-dot.completed { background: #22c55e; }

.todo-copy { min-width: 0; }
.todo-title { font-size: 13px; font-weight: 600; color: var(--text); }
.todo-desc { margin-top: 4px; font-size: 12px; color: var(--text-2); line-height: 1.5; }

.todo-status { font-size: 12px; font-weight: 500; white-space: nowrap; color: var(--text-3); }
.todo-status.in_progress { color: #f59e0b; }
.todo-status.completed { color: #22c55e; }

/* 思考块 */
.thinking-block { margin-bottom: 12px; }

.thinking-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: var(--surface-2);
  border-radius: 8px;
  border: 1px solid var(--border);
  cursor: pointer;
  transition: all 0.15s;
}

.thinking-header:hover { background: var(--surface-3); }
.thinking-icon { font-size: 14px; }
.thinking-title { flex: 1; font-size: 13px; font-weight: 500; color: var(--text-2); }
.thinking-toggle { font-size: 12px; color: var(--text-3); }

.thinking-body {
  margin-top: 8px;
  padding: 12px;
  background: var(--surface);
  border-radius: 8px;
  border: 1px solid var(--border);
  font-size: 13px;
  color: var(--text-2);
  line-height: 1.6;
  white-space: pre-wrap;
}

/* 输入区 */
.chat-input-area {
  padding: 16px 20px 20px;
  border-top: 1px solid var(--border);
  background: var(--surface);
}

.input-wrapper {
  background: var(--surface-2);
  border-radius: 14px;
  padding: 14px 16px;
  border: 1px solid var(--border);
}

.chat-input {
  width: 100%;
  background: transparent;
  border: none;
  color: var(--text);
  font-size: 15px;
  resize: none;
  outline: none;
  font-family: var(--font);
  line-height: 1.5;
}

.chat-input::placeholder { color: var(--text-3); }
.chat-input:disabled { opacity: .5; cursor: not-allowed; }

.input-actions { display: flex; justify-content: space-between; align-items: center; margin-top: 12px; }

.send-btn {
  background: var(--accent);
  border: none;
  border-radius: 8px;
  padding: 10px 22px;
  color: #fff;
  font-size: 14px;
  cursor: pointer;
  transition: opacity .15s, transform .1s;
  display: flex;
  align-items: center;
  gap: 6px;
}

.send-btn:hover:not(:disabled) { opacity: .85; }
.send-btn:active:not(:disabled) { transform: scale(.95); }
.send-btn:disabled { opacity: .4; cursor: not-allowed; }

.interrupt-hint {
  margin-top: 12px;
  text-align: center;
  font-size: 13px;
  color: var(--accent);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

/* 模态框 */
.modal-overlay {
  position: fixed;
  top: 0; left: 0; right: 0; bottom: 0;
  background: rgba(0,0,0,.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  background: var(--surface);
  border-radius: 12px;
  border: 1px solid var(--border);
  width: 90%;
  max-width: 400px;
  box-shadow: 0 10px 40px rgba(0,0,0,.2);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
}

.modal-header h3 { margin: 0; font-size: 16px; color: var(--text); }

.modal-close {
  background: none;
  border: none;
  color: var(--text-3);
  font-size: 24px;
  cursor: pointer;
  padding: 0;
  width: 30px; height: 30px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.modal-close:hover { color: var(--text); }
.modal-body { padding: 20px; }

.modal-input {
  width: 100%;
  padding: 10px 14px;
  border-radius: 8px;
  border: 1px solid var(--border-strong);
  background: var(--surface-2);
  color: var(--text);
  font-size: 14px;
  outline: none;
  box-sizing: border-box;
}

.modal-input:focus { border-color: var(--accent); }
.modal-body p { margin: 0; color: var(--text-2); font-size: 14px; }

.modal-footer {
  padding: 12px 20px 20px;
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

.modal-btn {
  padding: 8px 20px;
  border-radius: 8px;
  border: 1px solid var(--border-strong);
  background: var(--surface-2);
  color: var(--text);
  font-size: 14px;
  cursor: pointer;
  transition: all .15s;
}

.modal-btn:hover { border-color: var(--text-3); }
.modal-btn.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
.modal-btn.primary:hover { opacity: .85; }
.modal-btn.danger { background: var(--red); border-color: var(--red); color: #fff; }
.modal-btn.danger:hover { opacity: .85; }
</style>