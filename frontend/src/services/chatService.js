import api from './api'

export const chatService = {
  sendMessage(query, conversationId = null, knowledgeId = null) {
    return new Promise((resolve, reject) => {
      const eventSource = new EventSource(
        `${api.defaults.baseURL}/chat?` + 
        new URLSearchParams({
          query,
          conversation_id: conversationId || '',
          knowledge_id: knowledgeId || ''
        })
      )

      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data)
          if (data.interruption) {
            eventSource.close()
            resolve({ conversationId: data.conversation_id })
          } else {
            if (window.onChatMessage) {
              window.onChatMessage(data)
            }
          }
        } catch (e) {
          if (window.onChatMessage) {
            window.onChatMessage(event.data)
          }
        }
      }

      eventSource.onerror = (error) => {
        eventSource.close()
        reject(error)
      }
    })
  },

  async sendChatRequest(request) {
    const response = await api.post('/chat', request)
    return response
  },

  streamChat(query, conversationId = null, knowledgeId = null) {
    const xhr = new XMLHttpRequest()
    const url = `${api.defaults.baseURL}/chat`
    
    xhr.open('POST', url, true)
    xhr.setRequestHeader('Content-Type', 'application/json')
    xhr.setRequestHeader('Authorization', `Bearer ${localStorage.getItem('token')}`)
    
    return xhr
  }
}

export default chatService
