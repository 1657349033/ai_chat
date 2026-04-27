import axios from 'axios'
import { message } from 'ant-design-vue'
import { useUserStore } from '@/stores/user'

const api = axios.create({
  baseURL: "/api",
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

api.interceptors.request.use(
  (config) => {
    const userStore = useUserStore()
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

api.interceptors.response.use(
  (response) => {
    const data = response.data
    console.log('API响应:', data)

    if (response.status !== 200) {
      message.error('请求失败')
      return Promise.reject(new Error('请求失败'))
    }

    if (response.config.url && (response.config.url.includes('/login') || response.config.url.includes('/token'))) {
      return data
    }

    if (data.code === 200) {
      return data.data !== undefined ? data.data : data
    } else {
      message.error(data.message || '请求失败')
      return Promise.reject(new Error(data.message || '请求失败'))
    }
  },
  (error) => {
    const userStore = useUserStore()
    console.error('API错误:', error)

    if (error.response?.status === 401) {
      message.error('登录已过期，请重新登录')
      userStore.logout()
      window.location.href = '/login'
    } else if (error.response?.data?.message) {
      message.error(error.response.data.message)
    } else {
      message.error(error.response?.data?.detail || error.message || '网络错误')
    }
    return Promise.reject(error)
  }
)

export default api
