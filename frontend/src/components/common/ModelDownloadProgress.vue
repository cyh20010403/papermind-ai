<template>
  <div v-if="visible" class="download-progress-bar">
    <div class="dp-header">
      <div class="dp-title">
        <el-icon :size="16" class="spin-icon" v-if="progress.status === 'downloading'">
          <Loading />
        </el-icon>
        <el-icon :size="16" color="var(--el-color-success)" v-else-if="progress.status === 'completed'">
          <CircleCheck />
        </el-icon>
        <span>{{ statusText }}</span>
      </div>
      <span class="dp-percent">{{ displayPercent }}%</span>
    </div>

    <el-progress
      :percentage="displayPercent"
      :stroke-width="8"
      :status="progress.status === 'error' ? 'exception' : progress.status === 'completed' ? 'success' : undefined"
      striped
      striped-flow
    />

    <div class="dp-detail" v-if="progress.status === 'downloading'">
      <span class="dp-file">文件: {{ progress.current_file || '—' }}</span>
      <span class="dp-count">{{ progress.completed_files }}/{{ progress.total_files }}</span>
      <span class="dp-size">{{ formatBytes(progress.downloaded_bytes) }} / {{ formatBytes(progress.total_bytes) }}</span>
    </div>

    <div class="dp-detail error" v-if="progress.status === 'error'">
      <span>下载失败: {{ progress.error }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { Loading, CircleCheck } from '@element-plus/icons-vue'
import { getEmbeddingProgress, type EmbeddingProgress } from '@/api/embedding.api'

const progress = ref<EmbeddingProgress>({
  status: 'idle',
  progress: 0,
  current_file: '',
  downloaded_bytes: 0,
  total_bytes: 0,
  completed_files: 0,
  total_files: 0,
  error: null,
  model_loaded: false,
})

let timer: ReturnType<typeof setInterval> | null = null

const visible = computed(() => {
  return progress.value.status === 'downloading'
    || progress.value.status === 'scanning'
    || progress.value.status === 'error'
})

const displayPercent = computed(() => {
  return Math.round(progress.value.progress * 10) / 10
})

const statusText = computed(() => {
  switch (progress.value.status) {
    case 'scanning': return '正在扫描模型文件...'
    case 'downloading': return '正在下载 Embedding 模型'
    case 'completed': return '模型下载完成'
    case 'error': return '模型下载失败'
    default: return ''
  }
})

function formatBytes(bytes: number): string {
  if (bytes === 0) return '0B'
  if (bytes >= 1_000_000_000) return (bytes / 1_000_000_000).toFixed(1) + 'GB'
  if (bytes >= 1_000_000) return (bytes / 1_000_000).toFixed(1) + 'MB'
  return (bytes / 1_000).toFixed(1) + 'KB'
}

async function poll() {
  try {
    const data = await getEmbeddingProgress()
    progress.value = data
    if (data.status === 'completed' || (data.status === 'idle' && data.model_loaded)) {
      stopPolling()
    }
  } catch {
    // 忽略轮询错误
  }
}

function startPolling() {
  stopPolling()
  poll()
  timer = setInterval(poll, 2000)
}

function stopPolling() {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
}

onMounted(() => {
  startPolling()
})

onUnmounted(() => {
  stopPolling()
})
</script>

<style scoped>
.download-progress-bar {
  padding: 16px;
  background: var(--el-color-warning-light-9);
  border: 1px solid var(--el-color-warning-light-7);
  border-radius: var(--radius-sm, 8px);
  margin-bottom: 20px;
}

.dp-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.dp-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.9rem;
  font-weight: 500;
  color: var(--text-primary);
}

.dp-percent {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--el-color-warning);
}

.dp-detail {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 8px;
  font-size: 0.78rem;
  color: var(--text-tertiary);
  flex-wrap: wrap;
}

.dp-detail.error {
  color: var(--el-color-danger);
}

.dp-file {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
}

.dp-count,
.dp-size {
  flex-shrink: 0;
}

.spin-icon {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
</style>
