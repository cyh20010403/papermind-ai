/**
 * 会话管理 API
 */

import client from './client'
import type { Session, SessionListResponse } from '@/types/chat'

/** 创建会话 */
export async function createSession(data?: {
  title?: string
  paper_ids?: string[]
}): Promise<Session> {
  const { data: res } = await client.post('/sessions', data || {})
  return res
}

/** 获取会话列表 */
export async function getSessions(params?: {
  page?: number
  page_size?: number
}): Promise<SessionListResponse> {
  const { data } = await client.get('/sessions', { params })
  return data
}

/** 获取会话详情 */
export async function getSession(id: string): Promise<Session> {
  const { data } = await client.get(`/sessions/${id}`)
  return data
}

/** 更新会话 */
export async function updateSession(
  id: string,
  payload: { title?: string; paper_ids?: string[] }
): Promise<Session> {
  const { data } = await client.patch(`/sessions/${id}`, payload)
  return data
}

/** 删除会话 */
export async function deleteSession(id: string): Promise<void> {
  await client.delete(`/sessions/${id}`)
}
