<template>
  <div class="home-view">
    <!-- 头部 -->
    <ChatHeader />

    <!-- 消息列表 -->
    <MessageList
      :messages="chatStore.messages"
      :streaming-content="chatStore.streamingContent"
      :streaming-sources="chatStore.streamingSources"
      :is-generating="chatStore.isGenerating"
    />

    <!-- 输入区 -->
    <ChatInput
      :disabled="chatStore.isGenerating"
      placeholder="输入你的问题... (Shift+Enter 换行)"
      @submit="handleSend"
    />
  </div>
</template>

<script setup lang="ts">
import { onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import ChatHeader from '@/components/chat/ChatHeader.vue'
import MessageList from '@/components/chat/MessageList.vue'
import ChatInput from '@/components/chat/ChatInput.vue'
import { useChatStore } from '@/stores/chat.store'
import { useSessionStore } from '@/stores/session.store'
import { usePaperStore } from '@/stores/paper.store'

const route = useRoute()
const chatStore = useChatStore()
const sessionStore = useSessionStore()
const paperStore = usePaperStore()

onMounted(async () => {
  const restoredId = sessionStore.currentSessionId
  if (restoredId) {
    console.log('[Chat] restoring previous conversation:', restoredId)
    try {
      await chatStore.fetchMessages(restoredId)
      console.log('[Chat] active conversation restored:', restoredId)
    } catch {
      // 会话已失效 (如被其他标签页删除), 创建新会话
      console.log('[Chat] restored conversation not found, creating new one')
      sessionStore.currentSessionId = null
      await sessionStore.createSession()
      console.log('[Chat] new conversation created:', sessionStore.currentSessionId)
    }
  } else {
    console.log('[Chat] creating new conversation')
    await sessionStore.createSession()
    console.log('[Chat] new conversation created:', sessionStore.currentSessionId)
  }
})

/** 发送消息 */
async function handleSend(text: string) {
  const sessionId = sessionStore.currentSessionId
  if (!sessionId) {
    ElMessage.warning('请先创建或选择一个对话')
    return
  }

  // 检查是否选择了论文
  if (paperStore.selectedPaperIds.length === 0) {
    ElMessage.warning('请先选择至少一篇论文（点击右上角文档图标）')
    return
  }

  try {
    await chatStore.sendMessage(
      sessionId,
      text,
      paperStore.selectedPaperIds
    )
  } catch (err: any) {
    ElMessage.error(err.message || '回答生成失败')
  }
}
</script>

<style scoped>
.home-view {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}
</style>
