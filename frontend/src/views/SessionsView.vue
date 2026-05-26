<template>
  <div class="sessions-view">
    <div class="view-header">
      <h2>会话历史</h2>
      <el-button type="primary" :icon="Plus" @click="handleNew">
        新建对话
      </el-button>
    </div>

    <!-- 加载中 -->
    <div v-if="sessionStore.loading" class="list-loading">
      <el-skeleton :rows="6" animated />
    </div>

    <!-- 空状态 -->
    <div v-else-if="sessionStore.sessions.length === 0" class="list-empty">
      <el-icon :size="48" color="#d0d0d0"><ChatLineSquare /></el-icon>
      <p>还没有对话记录</p>
    </div>

    <!-- 会话列表 -->
    <div v-else class="session-grid">
      <div
        v-for="session in sessionStore.sessions"
        :key="session.id"
        class="session-card"
        @click="handleOpen(session.id)"
      >
        <div class="card-top">
          <el-icon :size="18" color="var(--accent-color)">
            <ChatDotSquare />
          </el-icon>
          <el-button
            text
            type="danger"
            :icon="Delete"
            size="small"
            @click.stop="handleDelete(session.id)"
          />
        </div>
        <h4 class="card-title truncate">{{ session.title }}</h4>
        <div class="card-meta">
          <span>{{ session.message_count }} 条消息</span>
          <span>{{ formatDate(session.updated_at) }}</span>
        </div>
        <div v-if="session.paper_ids?.length" class="card-papers">
          <el-tag size="small" type="info" effect="plain">
            {{ session.paper_ids.length }} 篇论文
          </el-tag>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Plus, Delete, ChatDotSquare, ChatLineSquare } from '@element-plus/icons-vue'
import { ElMessageBox } from 'element-plus'
import { useSessionStore } from '@/stores/session.store'
import { useChatStore } from '@/stores/chat.store'

const router = useRouter()
const sessionStore = useSessionStore()
const chatStore = useChatStore()

onMounted(() => {
  sessionStore.fetchSessions()
})

async function handleNew() {
  await sessionStore.createSession()
  chatStore.clearMessages()
  router.push('/')
}

function handleOpen(id: string) {
  sessionStore.switchSession(id)
  chatStore.clearMessages()
  chatStore.fetchMessages(id)
  router.push('/')
}

async function handleDelete(id: string) {
  try {
    await ElMessageBox.confirm('确定要删除此对话吗？', '确认', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await sessionStore.removeSession(id)
  } catch {
    // cancelled
  }
}

function formatDate(dateStr: string): string {
  const d = new Date(dateStr)
  const now = new Date()
  const diff = now.getTime() - d.getTime()

  if (diff < 3600000) {
    const min = Math.floor(diff / 60000)
    return `${min} 分钟前`
  }
  if (diff < 86400000) {
    return `今天 ${d.getHours().toString().padStart(2, '0')}:${d.getMinutes().toString().padStart(2, '0')}`
  }
  return `${d.getMonth() + 1}/${d.getDate()}`
}
</script>

<style scoped>
.sessions-view {
  height: 100%;
  overflow-y: auto;
  padding: 32px 40px;
  max-width: 900px;
  margin: 0 auto;
}

.view-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24px;
}

.view-header h2 {
  font-size: 1.4rem;
  font-weight: 700;
}

.list-loading {
  padding: 24px 0;
}

.list-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 64px 0;
  color: var(--text-tertiary);
  gap: 12px;
}

.session-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 12px;
}

.session-card {
  background: var(--bg-primary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 16px;
  cursor: pointer;
  transition: box-shadow 0.2s;
}

.session-card:hover {
  box-shadow: var(--shadow-sm);
}

.card-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.card-title {
  font-size: 0.9375rem;
  font-weight: 600;
  margin-bottom: 8px;
}

.card-meta {
  display: flex;
  gap: 12px;
  font-size: 0.8rem;
  color: var(--text-tertiary);
}

.card-papers {
  margin-top: 8px;
}
</style>
