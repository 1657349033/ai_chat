import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '@/services/api'

export const useConversationStore = defineStore('conversation', () => {
  const conversations = ref([])
  const currentConversation = ref(null)
  const messages = ref([])

  const fetchConversations = async () => {
    try {
      const response = await api.get('/conversation/')
      conversations.value = response || []
    } catch (error) {
      console.error('获取会话列表失败:', error)
      throw error
    }
  }

  const createConversation = async () => {
    try {
      const newConversation = await api.post('/conversation/')
      if (newConversation.title && !newConversation.name) {
        newConversation.name = newConversation.title
      }
      const exists = conversations.value.find(c => c.id === newConversation.id)
      if (!exists) {
        conversations.value.unshift(newConversation)
      }
      currentConversation.value = newConversation
      return newConversation
    } catch (error) {
      console.error('创建会话失败:', error)
      throw error
    }
  }

  const fetchMessages = async (conversationId) => {
    try {
      const response = await api.get(`/conversation/${conversationId}/messages`)
      messages.value = response || []
    } catch (error) {
      console.error('获取消息失败:', error)
      throw error
    }
  }

  const deleteConversation = async (conversationId) => {
    try {
      await api.delete(`/conversation/${conversationId}`)
      conversations.value = conversations.value.filter(c => c.id !== conversationId)
      if (currentConversation.value?.id === conversationId) {
        currentConversation.value = null
        messages.value = []
      }
    } catch (error) {
      console.error('删除会话失败:', error)
      throw error
    }
  }

  const updateConversationName = async (conversationId, name) => {
    try {
      await api.put('/conversation/name', { conversation_id: conversationId, name })
      const conversation = conversations.value.find(c => c.id === conversationId)
      if (conversation) {
        conversation.name = name
      }
    } catch (error) {
      console.error('更新会话名称失败:', error)
      throw error
    }
  }

  const setCurrentConversation = (conversation) => {
    currentConversation.value = conversation
  }

  return {
    conversations,
    currentConversation,
    messages,
    fetchConversations,
    createConversation,
    fetchMessages,
    deleteConversation,
    updateConversationName,
    setCurrentConversation
  }
})
