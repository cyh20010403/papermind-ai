/**
 * 论文管理 API
 */

import client from './client'
import type { Paper, PaperListResponse } from '@/types/paper'

/** 上传 PDF 论文 */
export async function uploadPaper(file: File): Promise<Paper> {
  const formData = new FormData()
  formData.append('file', file)

  const { data } = await client.post('/papers/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000, // 上传超时 2 分钟
  })
  return data
}

/** 获取论文列表 */
export async function getPapers(params?: {
  page?: number
  page_size?: number
  status?: string
  search?: string
}): Promise<PaperListResponse> {
  const { data } = await client.get('/papers', { params })
  return data
}

/** 获取论文详情 */
export async function getPaper(id: string): Promise<Paper> {
  const { data } = await client.get(`/papers/${id}`)
  return data
}

/** 删除论文 */
export async function deletePaper(id: string): Promise<void> {
  await client.delete(`/papers/${id}`)
}
