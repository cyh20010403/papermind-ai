/**
 * 对话状态管理 (Pinia)
 *
 * 管理:
 *   - 当前会话的消息列表
 *   - 流式输出的增量内容
 *   - 消息加载状态
 *   - 引用来源
 */

import { defineStore } from 'pinia'
import { ref, reactive } from 'vue'
import type { Message, CitationSource } from '@/types/chat'
import * as chatApi from '@/api/chat.api'
import { askQuestionStream, type SSEHandler } from '@/api/chat.api'

export const useChatStore = defineStore('chat', () => {
  // ==================== State ====================

  /** 消息列表 */
  const messages = ref<Message[]>([])

  /** 当前正在流式输出的内容 (增量追加) */
  const streamingContent = ref('')

  /** 当前流式输出的引用来源 */
  const streamingSources = ref<CitationSource[]>([])

  /** 是否正在加载消息历史 */
  const loadingHistory = ref(false)

  /** 是否正在生成回答 */
  const isGenerating = ref(false)

  /** SSE AbortController */
  let abortController: AbortController | null = null

  /** 消息总数 */
  const total = ref(0)

  // ==================== Actions ====================

  /** 加载消息历史 */
  async function fetchMessages(sessionId: string, page = 1, pageSize = 100) {
    loadingHistory.value = true
    try {
      const res = await chatApi.getMessages(sessionId, { page, page_size: pageSize })
      messages.value = res.items
      total.value = res.total
    } catch (err) {
      throw err
    } finally {
      loadingHistory.value = false
    }
  }

  /** 添加用户消息 (本地立即显示) */
  function addUserMessage(sessionId: string, content: string) {
    const msg: Message = {
      id: `temp-${Date.now()}`,
      session_id: sessionId,
      role: 'user',
      content,
      sources: [],
      token_count: 0,
      metadata: {},
      created_at: new Date().toISOString(),
    }
    messages.value.push(msg)
  }

  /** 发送消息 (流式) */
  async function sendMessage(
    sessionId: string,
    question: string,
    paperIds?: string[]
  ): Promise<void> {
    // 先添加用户消息
    addUserMessage(sessionId, question)

    // 重置流式状态
    streamingContent.value = ''
    streamingSources.value = []
    isGenerating.value = true

    return new Promise((resolve, reject) => {
      const handlers: SSEHandler = {
        onCitations: (sources) => {
          streamingSources.value = sources
        },
        onChunk: (text) => {
          streamingContent.value += text
        },
        onDone: (data) => {
          // 将完整回复加入消息列表
          const msg: Message = {
            id: `msg-${Date.now()}`,
            session_id: sessionId,
            role: 'assistant',
            content: data.content,
            sources: streamingSources.value,
            token_count: 0,
            metadata: {},
            created_at: new Date().toISOString(),
          }
          messages.value.push(msg)
          streamingContent.value = ''
          streamingSources.value = []
          isGenerating.value = false
          resolve()
        },
        onError: (error) => {
          isGenerating.value = false
          reject(new Error(error.message))
        },
      }

      abortController = askQuestionStream(
        sessionId,
        question,
        handlers,
        paperIds
      )
    })
  }

  /** 取消当前生成 */
  function cancelGeneration() {
    if (abortController) {
      abortController.abort()
      abortController = null
    }
    isGenerating.value = false
    streamingContent.value = ''
  }

  /** 清空消息 */
  function clearMessages() {
    messages.value = []
    streamingContent.value = ''
    streamingSources.value = []
  }

  return {
    messages,
    streamingContent,
    streamingSources,
    loadingHistory,
    isGenerating,
    total,
    fetchMessages,
    sendMessage,
    cancelGeneration,
    clearMessages,
    addUserMessage,
  }
})
