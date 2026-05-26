<template>
  <div class="citation-card" @click="expanded = !expanded">
    <div class="citation-header">
      <span class="citation-index">#{{ index }}</span>
      <span class="citation-score">
        <el-icon :size="12"><Link /></el-icon>
        {{ (source.score * 100).toFixed(0) }}% 相关
      </span>
      <span v-if="source.page_number" class="citation-page">
        第 {{ source.page_number }} 页
      </span>
    </div>
    <Transition name="fade">
      <div v-if="expanded" class="citation-body">
        <p class="citation-text">{{ source.content }}</p>
      </div>
    </Transition>
    <el-icon :size="14" class="expand-icon" :class="{ expanded }">
      <ArrowDown />
    </el-icon>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Link, ArrowDown } from '@element-plus/icons-vue'
import type { CitationSource } from '@/types/chat'

defineProps<{
  source: CitationSource
  index: number
}>()

const expanded = ref(false)
</script>

<style scoped>
.citation-card {
  background: var(--bg-secondary);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  padding: 8px 12px;
  cursor: pointer;
  transition: background 0.15s;
  position: relative;
}

.citation-card:hover {
  background: var(--bg-hover);
}

.citation-header {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 0.8rem;
}

.citation-index {
  font-weight: 600;
  color: var(--accent-color);
  min-width: 24px;
}

.citation-score {
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  gap: 4px;
}

.citation-page {
  color: var(--text-tertiary);
  margin-left: auto;
}

.citation-body {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid var(--border-light);
}

.citation-text {
  font-size: 0.8125rem;
  color: var(--text-secondary);
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 4;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.expand-icon {
  position: absolute;
  right: 12px;
  top: 50%;
  transform: translateY(-50%) rotate(0deg);
  transition: transform 0.2s;
  color: var(--text-tertiary);
}

.expand-icon.expanded {
  transform: translateY(-50%) rotate(180deg);
}
</style>
