<template>
  <div :class="['interrupt-card', `type-${interruptData.widget_type}`, { answered, 'is-historical': isHistorical }]">

    <!-- 标题 -->
    <div class="interrupt-title">
      <component :is="titleIcon" class="title-icon" />
      <span>{{ interruptData.title }}</span>
    </div>

    <!-- 说明文字 -->
    <div class="interrupt-message">{{ interruptData.message }}</div>

    <!-- 附加信息（如命令详情） -->
    <div v-if="interruptData.extra?.command" class="interrupt-extra">
      <code>{{ interruptData.extra.command }}</code>
    </div>

    <!-- ── widget: select 单选按钮 ── -->
    <div v-if="interruptData.widget_type === 'select'" class="options-group">
      <button
        v-for="opt in interruptData.options" :key="opt"
        :class="['option-btn', { selected: isHistorical && selectedOption === opt, disabled: isHistorical && selectedOption }]"
        :disabled="isHistorical && selectedOption"
        @click="!isHistorical && !selectedOption && emit('reply', opt)"
      >{{ opt }}</button>
    </div>

    <!-- ── widget: multi_select 多选 ── -->
    <div v-if="interruptData.widget_type === 'multi_select'" class="options-group multi">
      <button
        v-for="opt in interruptData.options" :key="opt"
        :class="['option-btn', { selected: isHistorical && (selectedOption || '').split(',').includes(opt), disabled: isHistorical && selectedOption }]"
        :disabled="isHistorical && selectedOption"
        @click="!isHistorical && !selectedOption && toggleMulti(opt)"
      >{{ opt }}</button>
      <button 
        v-if="!isHistorical && !selectedOption"
        class="confirm-multi-btn" 
        :disabled="multiSelected.length === 0" 
        @click="submitMulti"
      >
        确认选择 ({{ multiSelected.length }})
      </button>
    </div>

    <!-- ── widget: confirm 确认/取消 ── -->
    <div v-if="interruptData.widget_type === 'confirm'" class="confirm-group">
      <button 
        :class="['confirm-btn', 'danger', { selected: isHistorical && selectedOption === 'yes', disabled: isHistorical && selectedOption }]"
        :disabled="isHistorical && selectedOption"
        @click="!isHistorical && !selectedOption && emit('reply', 'yes')"
      >✅ 确认执行</button>
      <button 
        :class="['confirm-btn', 'cancel', { selected: isHistorical && selectedOption === 'no', disabled: isHistorical && selectedOption }]"
        :disabled="isHistorical && selectedOption"
        @click="!isHistorical && !selectedOption && emit('reply', 'no')"
      >❌ 取消</button>
    </div>

    <!-- ── widget: input 自由输入 ── -->
    <div v-if="interruptData.widget_type === 'input'" class="input-group">
      <textarea
        v-if="!isHistorical || !selectedOption"
        v-model="inputVal"
        :placeholder="interruptData.placeholder || '请输入...'"
        rows="3"
        class="interrupt-input"
        :disabled="isHistorical && selectedOption"
        @keydown.ctrl.enter="submitInput"
      />
      <div v-else class="historical-input-value">
        {{ selectedOption }}
      </div>
      <button 
        v-if="!isHistorical && !selectedOption"
        class="submit-btn" 
        :disabled="!inputVal.trim()" 
        @click="submitInput"
      >
        提交 (Ctrl+Enter)
      </button>
    </div>

    <!-- 已回答状态 -->
    <div v-if="answered" class="answered-badge">
      <span>✓ 已{{ answerLabel }}</span>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import {
  EnvironmentOutlined,
  ExclamationCircleOutlined,
  EditOutlined,
  CheckSquareOutlined,
  QuestionCircleOutlined,
} from '@ant-design/icons-vue'

const props = defineProps({
  interruptData: { type: Object, required: true },
  answered:      { type: Boolean, default: false },
  selectedOption:{ type: [String, Array], default: null },
  isHistorical:  { type: Boolean, default: false },
})

const emit = defineEmits(['reply'])

// 多选状态
const multiSelected = ref([])
const toggleMulti = (opt) => {
  const idx = multiSelected.value.indexOf(opt)
  idx === -1 ? multiSelected.value.push(opt) : multiSelected.value.splice(idx, 1)
}
const submitMulti = () => {
  if (multiSelected.value.length > 0)
    emit('reply', multiSelected.value.join(','))
}

// 自由输入状态
const inputVal = ref('')
const submitInput = () => {
  if (inputVal.value.trim()) emit('reply', inputVal.value.trim())
}

// 根据 widget_type 决定图标
const titleIcon = computed(() => ({
  select:       EnvironmentOutlined,
  multi_select: CheckSquareOutlined,
  confirm:      ExclamationCircleOutlined,
  input:        EditOutlined,
}[props.interruptData.widget_type] || QuestionCircleOutlined))

// 已回答的文字描述
const answerLabel = computed(() => {
  const w = props.interruptData.widget_type
  const v = props.selectedOption
  if (w === 'confirm') return v === 'yes' ? '确认' : '取消'
  if (w === 'input')   return `提交：${v}`
  return `选择：${v}`
})
</script>

<style scoped lang="less">
.interrupt-card {
  margin: 0 0 24px 56px;
  border-radius: 16px;
  padding: 18px 20px;
  border: 1px solid rgba(102, 126, 234, 0.2);
  background: linear-gradient(135deg, rgba(102,126,234,.06) 0%, rgba(118,75,162,.06) 100%);
  transition: opacity .3s;

  &.answered { opacity: 0.6; }

  // confirm 类型换红色调
  &.type-confirm {
    background: rgba(255, 77, 79, 0.04);
    border-color: rgba(255, 77, 79, 0.2);
    .interrupt-title .title-icon { color: #ff4d4f; }
  }

  .interrupt-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 15px;
    font-weight: 600;
    color: #1a1a2e;
    margin-bottom: 8px;
    .title-icon { color: #667eea; font-size: 16px; }
  }

  .interrupt-message {
    font-size: 14px;
    color: #555;
    margin-bottom: 14px;
    line-height: 1.6;
  }

  .interrupt-extra {
    margin-bottom: 14px;
    code {
      background: rgba(0,0,0,.06);
      padding: 6px 12px;
      border-radius: 8px;
      font-size: 13px;
      color: #e83e8c;
      display: block;
      word-break: break-all;
    }
  }

  // ── select / multi_select 按钮组 ──────────────────
  .options-group {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;

    &.multi { flex-direction: column; align-items: flex-start; }

    .option-btn {
      border-radius: 20px;
      border: 1.5px solid rgba(102,126,234,.35);
      background: #fff;
      color: #667eea;
      font-size: 14px;
      height: 36px;
      padding: 0 18px;
      cursor: pointer;
      transition: all .25s;

      &:hover {
        background: #667eea;
        color: #fff;
        border-color: #667eea;
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(102,126,234,.3);
      }

      &.selected {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: #fff;
        border-color: transparent;
      }
    }

    .confirm-multi-btn {
      margin-top: 4px;
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      color: #fff;
      border: none;
      border-radius: 8px;
      padding: 8px 20px;
      font-size: 14px;
      cursor: pointer;
      &:disabled { opacity: .4; cursor: not-allowed; }
    }
  }

  // ── confirm 按钮组 ────────────────────────────────
  .confirm-group {
    display: flex;
    gap: 12px;

    .confirm-btn {
      height: 36px;
      padding: 0 20px;
      border-radius: 8px;
      border: none;
      font-size: 14px;
      cursor: pointer;
      transition: all .2s;

      &.danger {
        background: #ff4d4f;
        color: #fff;
        &:hover { background: #cf1322; }
      }
      &.cancel {
        background: #f5f5f5;
        color: #666;
        &:hover { background: #e0e0e0; }
      }
    }
  }

  // ── input 文本框 ──────────────────────────────────
  .input-group {
    display: flex;
    flex-direction: column;
    gap: 10px;

    .interrupt-input {
      width: 100%;
      border: 1px solid rgba(102,126,234,.3);
      border-radius: 10px;
      padding: 10px 14px;
      font-size: 14px;
      color: #333;
      resize: vertical;
      outline: none;
      &:focus { border-color: #667eea; box-shadow: 0 0 0 2px rgba(102,126,234,.15); }
    }

    .submit-btn {
      align-self: flex-end;
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      color: #fff;
      border: none;
      border-radius: 8px;
      padding: 8px 20px;
      font-size: 14px;
      cursor: pointer;
      &:disabled { opacity: .4; cursor: not-allowed; }
    }
  }

  // ── 已回答徽章 ─────────────────────────────────────
  .answered-badge {
    font-size: 13px;
    color: #52c41a;
    display: flex;
    align-items: center;
    gap: 4px;
  }

  // 历史模式样式
  &.is-historical {
    .option-btn {
      &.selected {
        background: linear-gradient(135deg, #0369A1 0%, #0284C7 100%);
        color: #fff;
        border-color: transparent;
        box-shadow: 0 2px 8px rgba(3, 105, 161, 0.2);
      }
      
      &.disabled {
        opacity: 0.6;
        cursor: not-allowed;
        
        &:hover {
          transform: none;
          box-shadow: none;
        }
      }
    }
    
    .confirm-btn {
      &.selected {
        background: linear-gradient(135deg, #0369A1 0%, #0284C7 100%);
        color: #fff;
        box-shadow: 0 2px 8px rgba(3, 105, 161, 0.2);
      }
      
      &.disabled {
        opacity: 0.6;
        cursor: not-allowed;
      }
    }
    
    .historical-input-value {
      background: #F0F9FF;
      border: 1px solid #BAE6FD;
      border-radius: 10px;
      padding: 10px 14px;
      font-size: 14px;
      color: #0369A1;
    }
  }
}
</style>
