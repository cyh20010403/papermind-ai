<template>
  <div class="paper-selector">
    <h3 class="selector-title">选择论文</h3>
    <p class="selector-desc">选择用于当前对话的论文，AI 将在选定论文中检索相关内容</p>

    <div v-if="paperStore.loading" class="selector-loading">
      <el-skeleton :rows="2" animated />
    </div>

    <div v-else-if="paperStore.readyPapers.length === 0" class="selector-empty">
      <p>暂无已处理的论文</p>
      <router-link to="/papers" class="go-link">前往上传 →</router-link>
    </div>

    <div v-else class="selector-list">
      <div
        v-for="paper in paperStore.readyPapers"
        :key="paper.id"
        class="selector-item"
        :class="{ selected: paperStore.selectedPaperIds.includes(paper.id) }"
        @click="paperStore.togglePaperSelection(paper.id)"
      >
        <el-checkbox
          :model-value="paperStore.selectedPaperIds.includes(paper.id)"
          size="small"
        />
        <div class="item-info">
          <span class="item-name truncate">{{ paper.title || paper.filename }}</span>
          <span class="item-pages">{{ paper.pages || '?' }} 页</span>
        </div>
      </div>
    </div>

    <div v-if="paperStore.readyPapers.length > 0" class="selector-actions">
      <el-button size="small" text @click="paperStore.selectAllReady">全选</el-button>
      <el-button size="small" text @click="paperStore.deselectAll">取消</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { usePaperStore } from '@/stores/paper.store'

const paperStore = usePaperStore()

onMounted(() => {
  paperStore.fetchPapers()
})
</script>

<style scoped>
.paper-selector {
  padding: 8px 0;
}

.selector-title {
  font-size: 1rem;
  font-weight: 600;
  margin-bottom: 4px;
}

.selector-desc {
  font-size: 0.8rem;
  color: var(--text-tertiary);
  margin-bottom: 12px;
  line-height: 1.5;
}

.selector-loading {
  padding: 12px 0;
}

.selector-empty {
  text-align: center;
  padding: 24px 0;
  color: var(--text-tertiary);
  font-size: 0.875rem;
}

.go-link {
  display: inline-block;
  margin-top: 8px;
  color: var(--accent-color);
  text-decoration: none;
  font-weight: 500;
}

.selector-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
  max-height: 300px;
  overflow-y: auto;
}

.selector-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: background 0.15s;
}

.selector-item:hover {
  background: var(--bg-hover);
}

.selector-item.selected {
  background: var(--accent-light);
}

.item-info {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.item-name {
  flex: 1;
  font-size: 0.875rem;
  color: var(--text-primary);
}

.item-pages {
  font-size: 0.75rem;
  color: var(--text-tertiary);
  flex-shrink: 0;
}

.selector-actions {
  display: flex;
  gap: 8px;
  padding-top: 8px;
  margin-top: 8px;
  border-top: 1px solid var(--border-light);
}
</style>
