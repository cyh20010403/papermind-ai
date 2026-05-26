/**
 * Embedding API
 *
 * 模型下载进度查询
 */

import client from './client'

export interface EmbeddingProgress {
  status: 'idle' | 'scanning' | 'downloading' | 'completed' | 'error'
  progress: number
  current_file: string
  downloaded_bytes: number
  total_bytes: number
  completed_files: number
  total_files: number
  error: string | null
  model_loaded: boolean
}

/** 获取模型下载进度 */
export async function getEmbeddingProgress(): Promise<EmbeddingProgress> {
  const { data } = await client.get<EmbeddingProgress>('/embedding/progress')
  return data
}
