/**
 * 对话 API
 *
 * 流式对话使用 fetch + ReadableStream (而非 Axios),
 * 因为 Axios 对流式响应支持有限。
 */

import client from './client'
import type { Message, MessageListResponse } from '@/types/chat'

/** 获取消息历史 */
export async function getMessages(
  sessionId: string,
  params?: { page?: number; page_size?: number }
): Promise<MessageListResponse> {
  const { data } = await client.get(`/sessions/${sessionId}/messages`, { params })
  return data
}

/** 非流式提问 */
export async function askQuestion(
  sessionId: string,
  question: string,
  paperIds?: string[]
): Promise<{ answer: string; sources: any[]; message_id: string }> {
  const { data } = await client.post(`/sessions/${sessionId}/ask`, {
    question,
    paper_ids: paperIds,
  })
  return data
}

/** SSE 事件类型 */
export type SSEHandler = {
  onCitations?: (sources: any[]) => void
  onChunk?: (text: string) => void
  onDone?: (data: { content: string; sources: any[] }) => void
  onError?: (error: { message: string }) => void
}

/**
 * 流式提问 (SSE)
 *
 * 使用 fetch + ReadableStream 读取 SSE 流。
 * 每次收到 chunk 事件时调用 onChunk 回调。
 *
 * @param sessionId - 会话 ID
 * @param question - 问题
 * @param handlers - 事件处理器
 * @param paperIds - 检索范围 (可选)
 * @returns AbortController — 用于取消请求
 */
export function askQuestionStream(
  sessionId: string,
  question: string,
  handlers: SSEHandler,
  paperIds?: string[]
): AbortController {
  const controller = new AbortController()

  const body = JSON.stringify({
    question,
    paper_ids: paperIds,
  })

  fetch(`/api/v1/sessions/${sessionId}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body,
    signal: controller.signal,
  }).then(async (response) => {
    if (!response.ok) {
      handlers.onError?.({ message: `HTTP ${response.status}` })
      return
    }

    const reader = response.body?.getReader()
    if (!reader) return

    const decoder = new TextDecoder()
    let buffer = ''

    try {
      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })

        // 归一化换行符 (HTTP 响应可能使用 \r\n)
        buffer = buffer.replace(/\r\n/g, '\n')

        // 解析 SSE 事件 (可能一次收到多条)
        const lines = buffer.split('\n')
        buffer = lines.pop() || '' // 保留未完成的行

        let currentEvent = ''
        let currentData = ''

        for (const line of lines) {
          if (line.startsWith('event: ')) {
            currentEvent = line.slice(7).trim()
          } else if (line.startsWith('data: ')) {
            currentData = line.slice(6).trim()
          } else if (line === '' && currentData) {
            // 空行表示事件结束
            try {
              const parsed = JSON.parse(currentData)
              dispatchSSEEvent(currentEvent, parsed, handlers)
            } catch {
              // JSON 解析失败, 忽略
            }
            currentEvent = ''
            currentData = ''
          }
        }
      }

      // 处理 buffer 中剩余的数据
      if (buffer.startsWith('data: ')) {
        try {
          const parsed = JSON.parse(buffer.slice(6))
          dispatchSSEEvent('', parsed, handlers)
        } catch { /* ignore */ }
      }
    } catch (err: any) {
      if (err.name !== 'AbortError') {
        handlers.onError?.({ message: err.message || '流式请求失败' })
      }
    }
  }).catch((err) => {
    if (err.name !== 'AbortError') {
      handlers.onError?.({ message: err.message || '网络请求失败' })
    }
  })

  return controller
}

/** 分发 SSE 事件到对应处理器 */
function dispatchSSEEvent(
  event: string,
  data: any,
  handlers: SSEHandler
) {
  switch (event) {
    case 'citations':
      handlers.onCitations?.(data)
      break
    case 'chunk':
      handlers.onChunk?.(data.content || data)
      break
    case 'done':
      handlers.onDone?.(data)
      break
    case 'error':
      handlers.onError?.(data)
      break
  }
}
