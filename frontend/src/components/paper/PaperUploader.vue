<template>
  <div class="uploader-area">
    <!-- 拖拽上传区 -->
    <el-upload
      drag
      :auto-upload="false"
      :show-file-list="false"
      :on-change="handleFileChange"
      accept=".pdf"
      class="uploader"
    >
      <el-icon class="upload-icon" :size="40"><UploadFilled /></el-icon>
      <div class="upload-text">
        <p>将 PDF 论文拖拽到此处，或 <em>点击选择文件</em></p>
        <p class="upload-hint">支持 PDF 格式，单文件最大 50MB</p>
      </div>
    </el-upload>

    <!-- 上传进度 -->
    <div v-if="paperStore.uploading" class="upload-progress">
      <el-progress :percentage="100" :stroke-width="6" striped striped-flow />
      <p class="progress-text">正在上传并解析论文...</p>
    </div>

    <!-- 上传中列表 (已选文件) -->
    <div v-if="uploadQueue.length > 0" class="queue-list">
      <div
        v-for="(item, idx) in uploadQueue"
        :key="idx"
        class="queue-item"
      >
        <el-icon :size="16" color="var(--accent-color)"><Document /></el-icon>
        <span class="queue-name">{{ item.file.name }}</span>
        <span class="queue-size">{{ formatSize(item.file.size) }}</span>
        <el-button
          text
          type="danger"
          :icon="Delete"
          size="small"
          @click="removeFromQueue(idx)"
        />
      </div>

      <el-button
        type="primary"
        :icon="Upload"
        :loading="paperStore.uploading"
        @click="uploadAll"
        class="upload-btn"
      >
        上传 {{ uploadQueue.length }} 个文件
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { UploadFilled, Document, Delete, Upload } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { usePaperStore } from '@/stores/paper.store'

const paperStore = usePaperStore()

interface QueueItem {
  file: File
}

const uploadQueue = ref<QueueItem[]>([])

function handleFileChange(uploadFile: any) {
  const file = uploadFile.raw as File
  if (!file) return

  // 校验文件类型
  if (!file.name.toLowerCase().endsWith('.pdf')) {
    ElMessage.warning('仅支持 PDF 格式')
    return
  }

  // 校验文件大小
  if (file.size > 50 * 1024 * 1024) {
    ElMessage.warning('文件大小不能超过 50MB')
    return
  }

  // 检查是否已添加
  if (uploadQueue.value.some((item) => item.file.name === file.name)) {
    ElMessage.info(`"${file.name}" 已在队列中`)
    return
  }

  uploadQueue.value.push({ file })
}

function removeFromQueue(idx: number) {
  uploadQueue.value.splice(idx, 1)
}

async function uploadAll() {
  for (const item of uploadQueue.value) {
    try {
      await paperStore.uploadPaper(item.file)
    } catch {
      // 错误已在 API 拦截器中处理
    }
  }
  uploadQueue.value = []
  ElMessage.success('上传完成')
}

function formatSize(bytes: number): string {
  if (bytes < 1024 * 1024) {
    return (bytes / 1024).toFixed(1) + ' KB'
  }
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}
</script>

<style scoped>
.uploader-area {
  width: 100%;
}

.uploader {
  width: 100%;
}

.upload-icon {
  margin-bottom: 8px;
  color: var(--accent-color);
}

.upload-text {
  font-size: 0.9rem;
  color: var(--text-secondary);
}

.upload-text em {
  color: var(--accent-color);
  font-style: normal;
  font-weight: 500;
}

.upload-hint {
  font-size: 0.8rem;
  color: var(--text-tertiary);
  margin-top: 4px;
}

.upload-progress {
  margin-top: 16px;
  text-align: center;
}

.progress-text {
  font-size: 0.85rem;
  color: var(--text-secondary);
  margin-top: 8px;
}

.queue-list {
  margin-top: 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.queue-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  background: var(--bg-secondary);
  border-radius: var(--radius-sm);
  font-size: 0.875rem;
}

.queue-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--text-primary);
}

.queue-size {
  color: var(--text-tertiary);
  font-size: 0.8rem;
  flex-shrink: 0;
}

.upload-btn {
  margin-top: 8px;
  width: 100%;
}
</style>
