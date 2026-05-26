<template>
  <div class="empty-state">
    <div class="empty-icon">
      <el-icon :size="48"><ChatLineSquare /></el-icon>
    </div>
    <h2 class="empty-title">PaperMind AI</h2>
    <p class="empty-subtitle">论文智能问答系统</p>

    <div class="tips">
      <div class="tip-item">
        <el-icon :size="16"><Upload /></el-icon>
        <span>上传 PDF 论文</span>
      </div>
      <div class="tip-arrow">
        <el-icon :size="14"><ArrowRight /></el-icon>
      </div>
      <div class="tip-item">
        <el-icon :size="16"><Search /></el-icon>
        <span>语义检索内容</span>
      </div>
      <div class="tip-arrow">
        <el-icon :size="14"><ArrowRight /></el-icon>
      </div>
      <div class="tip-item">
        <el-icon :size="16"><ChatDotRound /></el-icon>
        <span>AI 智能问答</span>
      </div>
    </div>

    <p class="empty-hint">在下方输入问题开始对话，或从侧边栏选择已有会话</p>
  </div>
</template>

<script setup lang="ts">
import {
  ChatLineSquare,
  Upload,
  Search,
  ChatDotRound,
  ArrowRight,
} from '@element-plus/icons-vue'
</script>

<style scoped>
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  padding: 40px 24px;
  text-align: center;
}

.empty-icon {
  color: var(--accent-color);
  margin-bottom: 16px;
  opacity: 0.6;
}

.empty-title {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 4px;
}

.empty-subtitle {
  font-size: 0.95rem;
  color: var(--text-tertiary);
  margin-bottom: 36px;
}

.tips {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 32px;
  flex-wrap: wrap;
  justify-content: center;
}

.tip-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  font-size: 0.875rem;
  color: var(--text-secondary);
}

.tip-arrow {
  color: var(--text-tertiary);
}

.empty-hint {
  font-size: 0.8rem;
  color: var(--text-tertiary);
}
</style>
