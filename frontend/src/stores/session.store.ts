/**
 * 会话状态管理 (Pinia)
 *
 * 管理:
 *   - 会话列表
 *   - 当前活跃会话
 *   - 会话创建/切换/删除
 */

import { defineStore } from 'pinia'
import { ref, computed, watch } from 'vue'
import type { Session } from '@/types/chat'
import * as sessionsApi from '@/api/sessions.api'

const STORAGE_KEY = 'papermind_active_session_id'

export const useSessionStore = defineStore('session', () => {
  // ==================== State ====================

  /** 会话列表 */
  const sessions = ref<Session[]>([])

  /** 当前会话 ID (从 localStorage 恢复) */
  const currentSessionId = ref<string | null>(
    localStorage.getItem(STORAGE_KEY)
  )

  /** 加载状态 */
  const loading = ref(false)

  /** 总数 */
  const total = ref(0)

  // 持久化 currentSessionId 到 localStorage
  watch(currentSessionId, (id) => {
    if (id) {
      localStorage.setItem(STORAGE_KEY, id)
    } else {
      localStorage.removeItem(STORAGE_KEY)
    }
  })

  // ==================== Getters ====================

  /** 当前会话对象 */
  const currentSession = computed(() =>
    sessions.value.find((s) => s.id === currentSessionId.value) || null
  )

  // ==================== Actions ====================

  /** 获取会话列表 */
  async function fetchSessions(page = 1, pageSize = 50) {
    loading.value = true
    try {
      const res = await sessionsApi.getSessions({ page, page_size: pageSize })
      sessions.value = res.items
      total.value = res.total
    } finally {
      loading.value = false
    }
  }

  /** 创建新会话 */
  async function createSession(title?: string, paperIds?: string[]): Promise<Session> {
    const session = await sessionsApi.createSession({ title, paper_ids: paperIds })
    sessions.value.unshift(session)
    currentSessionId.value = session.id
    return session
  }

  /** 切换到指定会话 */
  function switchSession(id: string) {
    currentSessionId.value = id
  }

  /** 删除会话 */
  async function removeSession(id: string) {
    await sessionsApi.deleteSession(id)
    sessions.value = sessions.value.filter((s) => s.id !== id)
    if (currentSessionId.value === id) {
      currentSessionId.value = sessions.value[0]?.id || null
    }
  }

  /** 更新会话 */
  async function updateSession(id: string, data: { title?: string; paper_ids?: string[] }) {
    const updated = await sessionsApi.updateSession(id, data)
    const idx = sessions.value.findIndex((s) => s.id === id)
    if (idx !== -1) {
      sessions.value[idx] = updated
    }
  }

  return {
    sessions,
    currentSessionId,
    currentSession,
    loading,
    total,
    fetchSessions,
    createSession,
    switchSession,
    removeSession,
    updateSession,
  }
})
