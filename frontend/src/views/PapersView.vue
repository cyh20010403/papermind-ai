<template>
  <div class="papers-view">
    <div class="view-header">
      <h2>论文管理</h2>
      <p class="view-desc">上传 PDF 论文，系统将自动解析并建立索引</p>
    </div>

    <!-- 上传区域 -->
    <ModelDownloadProgress />
    <PaperUploader />

    <!-- 论文列表 -->
    <div class="papers-section">
      <div class="section-header">
        <h3>论文列表</h3>
        <el-input
          v-model="searchQuery"
          placeholder="搜索论文..."
          :prefix-icon="Search"
          clearable
          size="small"
          class="search-input"
        />
      </div>

      <!-- 加载中 -->
      <div v-if="paperStore.loading" class="list-loading">
        <el-skeleton :rows="4" animated />
      </div>

      <!-- 空状态 -->
      <div v-else-if="paperStore.papers.length === 0" class="list-empty">
        <el-icon :size="48" color="#d0d0d0"><FolderOpened /></el-icon>
        <p>还没有论文，上传 PDF 开始使用</p>
      </div>

      <!-- 列表 -->
      <div v-else class="paper-list">
        <PaperCard
          v-for="paper in filteredPapers"
          :key="paper.id"
          :paper="paper"
          :is-selected="paperStore.selectedPaperIds.includes(paper.id)"
          @delete="handleDelete"
          @toggle="paperStore.togglePaperSelection"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { Search, FolderOpened } from '@element-plus/icons-vue'
import { ElMessageBox } from 'element-plus'
import { usePaperStore } from '@/stores/paper.store'
import PaperUploader from '@/components/paper/PaperUploader.vue'
import PaperCard from '@/components/paper/PaperCard.vue'
import ModelDownloadProgress from '@/components/common/ModelDownloadProgress.vue'

const paperStore = usePaperStore()
const searchQuery = ref('')

onMounted(() => {
  paperStore.fetchPapers()
})

const filteredPapers = computed(() => {
  if (!searchQuery.value) return paperStore.papers
  const q = searchQuery.value.toLowerCase()
  return paperStore.papers.filter(
    (p) =>
      p.title.toLowerCase().includes(q) ||
      p.filename.toLowerCase().includes(q)
  )
})

async function handleDelete(id: string) {
  try {
    await ElMessageBox.confirm('确定要删除这篇论文吗？将同时删除其向量索引。', '确认删除', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await paperStore.deletePaper(id)
  } catch {
    // 取消删除
  }
}
</script>

<style scoped>
.papers-view {
  height: 100%;
  overflow-y: auto;
  padding: 32px 40px;
  max-width: 900px;
  margin: 0 auto;
}

.view-header {
  margin-bottom: 24px;
}

.view-header h2 {
  font-size: 1.4rem;
  font-weight: 700;
}

.view-desc {
  font-size: 0.9rem;
  color: var(--text-tertiary);
  margin-top: 4px;
}

.papers-section {
  margin-top: 32px;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.section-header h3 {
  font-size: 1.05rem;
  font-weight: 600;
}

.search-input {
  width: 200px;
}

.list-loading {
  padding: 24px 0;
}

.list-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 48px 0;
  color: var(--text-tertiary);
  gap: 12px;
}

.paper-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
</style>
