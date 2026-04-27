<template>
  <div class="login-container">
    <div class="login-card">
      <div class="login-header">
        <div class="logo">D</div>
        <h1>AI智能助手</h1>
        <p>欢迎回来，请登录您的账户</p>
      </div>

      <div class="login-form">
        <div class="form-tabs">
          <button
            :class="['tab-btn', { active: isLogin }]"
            @click="isLogin = true"
          >登录</button>
          <button
            :class="['tab-btn', { active: !isLogin }]"
            @click="isLogin = false"
          >注册</button>
        </div>

        <div class="form-group">
          <label>邮箱</label>
          <input
            type="email"
            v-model="email"
            placeholder="请输入邮箱"
            @keydown.enter="handleSubmit"
          />
        </div>

        <div class="form-group">
          <label>密码</label>
          <input
            type="password"
            v-model="password"
            placeholder="请输入密码"
            @keydown.enter="handleSubmit"
          />
        </div>

        <div v-if="!isLogin" class="form-group">
          <label>确认密码</label>
          <input
            type="password"
            v-model="confirmPassword"
            placeholder="请再次输入密码"
            @keydown.enter="handleSubmit"
          />
        </div>

        <button
          class="submit-btn"
          :disabled="loading || !canSubmit"
          @click="handleSubmit"
        >
          <span v-if="loading" class="loading-dots"><span></span><span></span><span></span></span>
          <span v-else>{{ isLogin ? '登录' : '注册' }}</span>
        </button>

        <div v-if="errorMsg" class="error-msg">
          {{ errorMsg }}
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import api from '@/services/api'

const router = useRouter()
const userStore = useUserStore()

const isLogin = ref(true)
const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const loading = ref(false)
const errorMsg = ref('')

const canSubmit = computed(() => {
  if (!email.value.trim() || !password.value.trim()) return false
  if (!isLogin.value && password.value !== confirmPassword.value) return false
  return true
})

const handleSubmit = async () => {
  if (!canSubmit.value || loading.value) return
  
  loading.value = true
  errorMsg.value = ''

  try {
    if (isLogin.value) {
      // 登录
      const response = await api.post('/auth/token', {
        email: email.value,
        password: password.value
      })
      
      // 登录接口可能返回 access_token 或直接返回 token
      const token = response.access_token || response.token
      if (token) {
        userStore.setToken(token)
        // 获取用户信息
        try {
          await userStore.fetchUserInfo()
        } catch {
          // 忽略获取用户信息的错误
        }
        router.push('/')
      }
    } else {
      // 注册
      await api.post('/auth/register', {
        email: email.value,
        password: password.value,
        username: 'AI智能助手'
      })
      
      // 注册成功后自动登录
      const response = await api.post('/auth/token', {
        email: email.value,
        password: password.value
      })
      
      const token = response.access_token || response.token
      if (token) {
        userStore.setToken(token)
        try {
          await userStore.fetchUserInfo()
        } catch {
          // 忽略获取用户信息的错误
        }
        router.push('/')
      }
    }
  } catch (error) {
    errorMsg.value = error.response?.data?.message || error.message || '操作失败，请重试'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  width: 100%;
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg);
}

.login-card {
  width: 100%;
  max-width: 420px;
  padding: 40px 32px;
  background: var(--surface);
  border-radius: 20px;
  border: 1px solid var(--border);
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.2);
}

.login-header {
  text-align: center;
  margin-bottom: 32px;
}

.login-header .logo {
  width: 64px;
  height: 64px;
  border-radius: 16px;
  background: var(--accent);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  font-weight: 700;
  color: #fff;
  margin: 0 auto 16px;
}

.login-header h1 {
  font-size: 24px;
  font-weight: 600;
  color: var(--text);
  margin: 0 0 8px;
}

.login-header p {
  font-size: 14px;
  color: var(--text-2);
  margin: 0;
}

.form-tabs {
  display: flex;
  background: var(--surface-2);
  border-radius: 10px;
  padding: 4px;
  margin-bottom: 24px;
}

.tab-btn {
  flex: 1;
  padding: 10px 16px;
  border: none;
  background: transparent;
  color: var(--text-3);
  font-size: 14px;
  font-weight: 500;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.tab-btn:hover {
  color: var(--text);
}

.tab-btn.active {
  background: var(--surface);
  color: var(--text);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-2);
  margin-bottom: 8px;
}

.form-group input {
  width: 100%;
  padding: 12px 16px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 10px;
  color: var(--text);
  font-size: 14px;
  outline: none;
  transition: border-color 0.2s;
  box-sizing: border-box;
}

.form-group input:focus {
  border-color: var(--accent);
}

.form-group input::placeholder {
  color: var(--text-3);
}

.submit-btn {
  width: 100%;
  padding: 14px 24px;
  background: var(--accent);
  border: none;
  border-radius: 10px;
  color: #fff;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.submit-btn:hover:not(:disabled) {
  opacity: 0.85;
}

.submit-btn:active:not(:disabled) {
  transform: scale(0.98);
}

.submit-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.loading-dots {
  display: inline-flex;
  gap: 4px;
}

.loading-dots span {
  width: 6px;
  height: 6px;
  background: #fff;
  border-radius: 50%;
  animation: bounce 1.4s ease-in-out infinite;
}

.loading-dots span:nth-child(2) {
  animation-delay: 0.16s;
}

.loading-dots span:nth-child(3) {
  animation-delay: 0.32s;
}

@keyframes bounce {
  0%, 80%, 100% {
    transform: scale(0.6);
    opacity: 0.3;
  }
  40% {
    transform: scale(1);
    opacity: 1;
  }
}

.error-msg {
  margin-top: 16px;
  padding: 12px 16px;
  background: rgba(212, 90, 90, 0.1);
  border: 1px solid rgba(212, 90, 90, 0.2);
  border-radius: 10px;
  color: var(--red);
  font-size: 13px;
  text-align: center;
}
</style>
