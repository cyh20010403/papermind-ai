/** 论文处理状态 */
export type PaperStatus = 'uploading' | 'pending' | 'processing' | 'ready' | 'failed' | 'deleted'

/** 论文实体 */
export interface Paper {
  id: string
  filename: string
  file_path: string
  file_size: number
  title: string
  authors: string[]
  abstract: string
  pages: number
  chunks_count: number
  status: PaperStatus
  error_message?: string
  metadata: Record<string, any>
  created_at: string
  updated_at: string
}

/** 论文列表响应 */
export interface PaperListResponse {
  items: Paper[]
  total: number
  page: number
  page_size: number
}
