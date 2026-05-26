<template>
  <div class="chat-header">
    <div class="header-left">
      <h2 class="header-title">{{ sessionStore.currentSession?.title || 'PaperMind AI' }}</h2>
      <span v-if="selectedCount > 0" class="paper-badge">
        {{ selectedCount }} 篇论文
      </span>
    </div>
    <div class="header-right">
      <el-popover placement="bottom-end" :width="320" trigger="click">
        <template #reference>
          <el-button :icon="Document" circle size="small" class="header-btn" />
        </template>
        <PaperSelector />
      </el-popover>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Document } from '@element-plus/icons-vue'
import { useSessionStore } from '@/stores/session.store'
import { usePaperStore } from '@/stores/paper.store'
import PaperSelector from '@/components/paper/PaperSelector.vue'

const sessionStore = useSessionStore()
const paperStore = usePaperStore()

const selectedCount = computed(() => paperStore.selectedPaperIds.length)
</script>

<style scoped>
.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: var(--header-height);
  padding: 0 24px;
  border-bottom: 1px solid var(--border-color);
  background: var(--bg-primary);
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-title {
  font-size: 1rem;
  font-weight: 600;
  color: var(--text-primary);
}

.paper-badge {
  font-size: 0.75rem;
  color: var(--accent-color);
  background: var(--accent-light);
  padding: 2px 10px;
  border-radius: 12px;
  font-weight: 500;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-btn {
  border: 1px solid var(--border-color);
}
</style>
