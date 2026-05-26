<template>
  <div class="paper-card" :class="{ failed: paper.status === 'failed' }">
    <div class="card-main">
      <!-- 图标 -->
      <div class="card-icon">
        <el-icon :size="24">
          <Document />
        </el-icon>
      </div>

      <!-- 信息 -->
      <div class="card-info">
        <h4 class="card-title truncate">{{ paper.title || paper.filename }}</h4>
        <div class="card-meta">
          <span v-if="paper.authors?.length" class="meta-item">
            {{ paper.authors.slice(0, 3).join(', ') }}
            <template v-if="paper.authors.length > 3"> 等</template>
          </span>
          <span class="meta-item">{{ formatSize(paper.file_size) }}</span>
          <span v-if="paper.pages" class="meta-item">{{ paper.pages }} 页</span>
        </div>
      </div>

      <!-- 状态 -->
      <div class="card-status">
        <el-tag
          :type="statusType"
          size="small"
          effect="plain"
        >
          {{ statusLabel }}
        </el-tag>
      </div>

      <!-- 操作 -->
      <div class="card-actions">
        <el-checkbox
          v-if="paper.status === 'ready'"
          :model-value="isSelected"
          @change="$emit('toggle', paper.id)"
        />
        <el-button
          text
          type="danger"
          :icon="Delete"
          size="small"
          @click="$emit('delete', paper.id)"
        />
      </div>
    </div>

    <!-- 错误信息 -->
    <div v-if="paper.error_message" class="card-error">
      {{ paper.error_message }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Document, Delete } from '@element-plus/icons-vue'
import type { Paper } from '@/types/paper'

const props = defineProps<{
  paper: Paper
  isSelected?: boolean
}>()

defineEmits<{
  delete: [id: string]
  toggle: [id: string]
}>()

const statusType = computed(() => {
  switch (props.paper.status) {
    case 'ready': return 'success'
    case 'processing': return 'warning'
    case 'failed': return 'danger'
    case 'pending': return 'info'
    default: return 'info'
  }
})

const statusLabel = computed(() => {
  switch (props.paper.status) {
    case 'ready': return '就绪'
    case 'processing': return '解析中'
    case 'failed': return '失败'
    case 'pending': return '等待中'
    case 'uploading': return '上传中'
    default: return props.paper.status
  }
})

function formatSize(bytes: number): string {
  if (bytes < 1024 * 1024) {
    return (bytes / 1024).toFixed(0) + ' KB'
  }
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}
</script>

<style scoped>
.paper-card {
  background: var(--bg-primary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 14px 16px;
  transition: box-shadow 0.2s;
}

.paper-card:hover {
  box-shadow: var(--shadow-sm);
}

.paper-card.failed {
  border-color: var(--danger-color);
  background: #fff5f5;
}

.card-main {
  display: flex;
  align-items: center;
  gap: 14px;
}

.card-icon {
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--accent-light);
  border-radius: var(--radius-sm);
  color: var(--accent-color);
  flex-shrink: 0;
}

.card-info {
  flex: 1;
  min-width: 0;
}

.card-title {
  font-size: 0.9375rem;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 4px;
}

.card-meta {
  display: flex;
  gap: 12px;
  font-size: 0.8rem;
  color: var(--text-tertiary);
}

.card-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

.card-error {
  margin-top: 8px;
  padding: 6px 10px;
  background: #fff0f0;
  border-radius: var(--radius-sm);
  font-size: 0.8rem;
  color: var(--danger-color);
}
</style>
