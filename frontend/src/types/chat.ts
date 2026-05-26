/** 消息角色 */
export type MessageRole = 'user' | 'assistant' | 'system'

/** 引用来源 */
export interface CitationSource {
  chunk_id: string
  paper_id: string
  paper_title: string
  content: string
  page_number: number
  score: number
}

/** 对话消息 */
export interface Message {
  id: string
  session_id: string
  role: MessageRole
  content: string
  sources: CitationSource[]
  token_count: number
  metadata: Record<string, any>
  created_at: string
}

/** 会话 */
export interface Session {
  id: string
  title: string
  paper_ids: string[]
  status: 'active' | 'archived' | 'deleted'
  message_count: number
  token_count: number
  metadata: Record<string, any>
  created_at: string
  updated_at: string
}

/** 会话列表响应 */
export interface SessionListResponse {
  items: Session[]
  total: number
  page: number
  page_size: number
}

/** 消息列表响应 */
export interface MessageListResponse {
  items: Message[]
  total: number
  page: number
  page_size: number
}

/** SSE 事件类型 */
export type SSEEventType = 'citations' | 'chunk' | 'done' | 'error'

/** SSE 事件 */
export interface SSEEvent {
  type: SSEEventType
  data: any
}
