<template>
  <div class="message-row" :class="message.role">
    <!-- 头像 -->
    <div class="avatar">
      <el-icon v-if="message.role === 'assistant'" :size="18">
        <MagicStick />
      </el-icon>
      <el-icon v-else :size="18">
        <User />
      </el-icon>
    </div>

    <!-- 内容 -->
    <div class="message-content">
      <div class="message-bubble">
        <div v-if="message.role === 'assistant'" class="role-label">PaperMind AI</div>
        <MarkdownRenderer :content="message.content" />
      </div>

      <!-- 引用来源 -->
      <div v-if="message.sources && message.sources.length > 0" class="sources-section">
        <div class="sources-header" @click="showSources = !showSources">
          <el-icon :size="14"><Link /></el-icon>
          <span>{{ message.sources.length }} 个引用来源</span>
          <el-icon :size="12" :class="{ rotated: showSources }"><ArrowDown /></el-icon>
        </div>
        <Transition name="fade">
          <div v-if="showSources" class="sources-list">
            <CitationCard
              v-for="(source, idx) in message.sources"
              :key="idx"
              :source="source"
              :index="idx + 1"
            />
          </div>
        </Transition>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { MagicStick, User, Link, ArrowDown } from '@element-plus/icons-vue'
import type { Message } from '@/types/chat'
import MarkdownRenderer from './MarkdownRenderer.vue'
import CitationCard from './CitationCard.vue'

defineProps<{
  message: Message
}>()

const showSources = ref(false)
</script>

<style scoped>
.message-row {
  display: flex;
  gap: 16px;
  padding: 16px 24px;
  max-width: 820px;
  margin: 0 auto;
  width: 100%;
}

.message-row.user {
  /* user messages have no special background */
}

.avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.message-row.assistant .avatar {
  background: var(--accent-color);
  color: white;
}

.message-row.user .avatar {
  background: #5436da;
  color: white;
}

.message-content {
  flex: 1;
  min-width: 0;
}

.message-bubble {
  font-size: 0.9375rem;
  line-height: 1.7;
}

.role-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 4px;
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
  cursor: pointer;
  user-select: none;
}

.sources-header:hover {
  opacity: 0.8;
}

.sources-header .rotated {
  transform: rotate(180deg);
}

.sources-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 8px;
}
</style>
