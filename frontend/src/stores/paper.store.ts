/**
 * 论文状态管理 (Pinia)
 *
 * 管理:
 *   - 论文列表
 *   - 上传状态
 *   - 选中的论文 (用于限定检索范围)
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Paper } from '@/types/paper'
import * as papersApi from '@/api/papers.api'

export const usePaperStore = defineStore('paper', () => {
  // ==================== State ====================

  /** 论文列表 */
  const papers = ref<Paper[]>([])

  /** 加载状态 */
  const loading = ref(false)

  /** 上传进度 (百分比) */
  const uploadProgress = ref(0)

  /** 是否正在上传 */
  const uploading = ref(false)

  /** 选中的论文 ID (用于限定 RAG 检索范围) */
  const selectedPaperIds = ref<string[]>([])

  /** 总数 */
  const total = ref(0)

  // ==================== Getters ====================

  /** 已 ready 的论文 */
  const readyPapers = computed(() =>
    papers.value.filter((p) => p.status === 'ready')
  )

  /** 选中的论文列表 */
  const selectedPapers = computed(() =>
    papers.value.filter((p) => selectedPaperIds.value.includes(p.id))
  )

  // ==================== Actions ====================

  /** 获取论文列表 */
  async function fetchPapers(params?: {
    page?: number
    page_size?: number
    status?: string
    search?: string
  }) {
    loading.value = true
    try {
      const res = await papersApi.getPapers(params)
      papers.value = res.items
      total.value = res.total
    } finally {
      loading.value = false
    }
  }

  /** 上传论文 */
  async function uploadPaper(file: File): Promise<Paper> {
    uploading.value = true
    uploadProgress.value = 0
    try {
      const paper = await papersApi.uploadPaper(file)
      papers.value.unshift(paper)
      return paper
    } finally {
      uploading.value = false
      uploadProgress.value = 100
    }
  }

  /** 删除论文 */
  async function deletePaper(id: string) {
    await papersApi.deletePaper(id)
    papers.value = papers.value.filter((p) => p.id !== id)
    selectedPaperIds.value = selectedPaperIds.value.filter((pid) => pid !== id)
  }

  /** 切换选中状态 */
  function togglePaperSelection(id: string) {
    const idx = selectedPaperIds.value.indexOf(id)
    if (idx === -1) {
      selectedPaperIds.value.push(id)
    } else {
      selectedPaperIds.value.splice(idx, 1)
    }
  }

  /** 全选/取消全选 */
  function selectAllReady() {
    selectedPaperIds.value = readyPapers.value.map((p) => p.id)
  }

  function deselectAll() {
    selectedPaperIds.value = []
  }

  return {
    papers,
    loading,
    uploading,
    uploadProgress,
    selectedPaperIds,
    total,
    readyPapers,
    selectedPapers,
    fetchPapers,
    uploadPaper,
    deletePaper,
    togglePaperSelection,
    selectAllReady,
    deselectAll,
  }
})
