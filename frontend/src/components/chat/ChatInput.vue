<template>
  <div class="chat-input-area">
    <div class="input-wrapper">
      <!-- 文本输入框 (自动增高) -->
      <textarea
        ref="textareaRef"
        v-model="inputText"
        class="chat-textarea"
        :placeholder="placeholder"
        :disabled="disabled"
        rows="1"
        @keydown.enter.exact="handleSubmit"
        @input="autoResize"
      />

      <!-- 发送按钮 -->
      <el-button
        type="primary"
        :icon="Promotion"
        circle
        class="send-btn"
        :disabled="!inputText.trim() || disabled"
        @click="handleSubmit"
      />
    </div>

    <!-- 提示信息 -->
    <p class="input-hint">
      PaperMind AI 基于上传的论文内容回答，请确保已上传并选择相关论文
    </p>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Promotion } from '@element-plus/icons-vue'

const props = defineProps<{
  disabled?: boolean
  placeholder?: string
}>()

const emit = defineEmits<{
  submit: [text: string]
}>()

const inputText = ref('')
const textareaRef = ref<HTMLTextAreaElement | null>(null)

/** 发送消息 */
function handleSubmit() {
  const text = inputText.value.trim()
  if (!text || props.disabled) return
  emit('submit', text)
  inputText.value = ''
  autoResize()
}

/** 自动调整高度 */
function autoResize() {
  const el = textareaRef.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 200) + 'px'
}
</script>

<style scoped>
.chat-input-area {
  flex-shrink: 0;
  padding: 16px 24px 24px;
  border-top: 1px solid var(--border-color);
  background: var(--bg-primary);
}

.input-wrapper {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  max-width: 820px;
  margin: 0 auto;
  padding: 8px 12px;
  background: var(--bg-primary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  transition: border-color 0.2s, box-shadow 0.2s;
}

.input-wrapper:focus-within {
  border-color: var(--accent-color);
  box-shadow: 0 0 0 2px rgba(16, 163, 127, 0.15);
}

.chat-textarea {
  flex: 1;
  border: none;
  outline: none;
  resize: none;
  font-family: var(--font-sans);
  font-size: 0.9375rem;
  line-height: 1.6;
  color: var(--text-primary);
  background: transparent;
  max-height: var(--input-max-height);
  padding: 4px 0;
}

.chat-textarea::placeholder {
  color: var(--text-tertiary);
}

.send-btn {
  flex-shrink: 0;
  margin-bottom: 2px;
}

.send-btn.is-disabled {
  opacity: 0.4;
}

.input-hint {
  text-align: center;
  font-size: 0.75rem;
  color: var(--text-tertiary);
  margin-top: 8px;
}
</style>
