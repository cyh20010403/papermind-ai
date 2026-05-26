<template>
  <div class="message-list" ref="listRef">
    <!-- 空状态 -->
    <EmptyState v-if="messages.length === 0 && !streamingContent" />

    <!-- 消息列表 -->
    <div v-else class="messages-container">
      <MessageBubble
        v-for="msg in messages"
        :key="msg.id"
        :message="msg"
      />

      <!-- 正在生成的回答 -->
      <div v-if="isGenerating" class="message-row assistant streaming-row">
        <div class="avatar">
          <el-icon :size="18"><MagicStick /></el-icon>
        </div>
        <div class="message-content">
          <div class="role-label">PaperMind AI</div>
          <div class="streaming-content">
            <MarkdownRenderer :content="streamingContent" />
            <span v-if="streamingContent" class="cursor-blink">|</span>
            <div v-else class="thinking-dots">
              <span class="dot" /><span class="dot" /><span class="dot" />
            </div>
          </div>

          <!-- 流式输出的引用 -->
          <div v-if="streamingSources.length > 0" class="sources-section">
            <div class="sources-header">
              <el-icon :size="14"><Link /></el-icon>
              <span>{{ streamingSources.length }} 个引用来源</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, watch } from 'vue'
import { MagicStick, Link } from '@element-plus/icons-vue'
import type { Message, CitationSource } from '@/types/chat'
import MessageBubble from './MessageBubble.vue'
import MarkdownRenderer from './MarkdownRenderer.vue'
import EmptyState from '../common/EmptyState.vue'

const props = defineProps<{
  messages: Message[]
  streamingContent: string
  streamingSources: CitationSource[]
  isGenerating: boolean
}>()

const listRef = ref<HTMLElement | null>(null)

/** 自动滚动到底部 */
function scrollToBottom() {
  nextTick(() => {
    if (listRef.value) {
      listRef.value.scrollTop = listRef.value.scrollHeight
    }
  })
}

// 监控消息和流式内容变化 → 自动滚动
watch(
  () => [
    props.messages.length,
    props.streamingContent.length,
    props.isGenerating,
  ],
  scrollToBottom,
  { flush: 'post' }
)
</script>

<style scoped>
.message-list {
  flex: 1;
  overflow-y: auto;
  padding: 0;
}

.messages-container {
  padding: 8px 0 24px;
}

.message-row {
  display: flex;
  gap: 16px;
  padding: 16px 24px;
  max-width: 820px;
  margin: 0 auto;
  width: 100%;
}

.avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  background: var(--accent-color);
  color: white;
}

.message-content {
  flex: 1;
  min-width: 0;
}

.role-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 4px;
}

.streaming-content {
  font-size: 0.9375rem;
  line-height: 1.7;
}

.cursor-blink {
  animation: blink 1s step-end infinite;
  color: var(--accent-color);
  font-weight: bold;
}

@keyframes blink {
  50% { opacity: 0; }
}

.thinking-dots {
  display: flex;
  gap: 4px;
  padding: 12px 0;
}

.dot {
  width: 8px;
  height: 8px;
  background: var(--accent-color);
  border-radius: 50%;
  animation: dotPulse 1.4s ease-in-out infinite;
}

.dot:nth-child(2) { animation-delay: 0.2s; }
.dot:nth-child(3) { animation-delay: 0.4s; }

@keyframes dotPulse {
  0%, 80%, 100% { opacity: 0.3; transform: scale(0.8); }
  40% { opacity: 1; transform: scale(1); }
}

.sources-section {
  margin-top: 12px;
  border-top: 1px solid var(--border-light);
  padding-top: 8px;
}

.sources-header {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.8rem;
  color: var(--accent-color);
}
</style>
