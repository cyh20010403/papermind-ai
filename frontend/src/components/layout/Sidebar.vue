<template>
  <div class="sidebar-content">
    <!-- Logo -->
    <div class="logo-area">
      <div class="logo-icon">
        <el-icon :size="22"><Document /></el-icon>
      </div>
      <span class="logo-text">PaperMind</span>
    </div>

    <!-- 新建对话 -->
    <div class="new-chat-btn">
      <el-button type="primary" :icon="Plus" @click="handleNewChat" class="btn-new">
        新对话
      </el-button>
    </div>

    <!-- 会话列表 -->
    <div class="session-list">
      <div class="list-header">
        <span class="list-title">对话历史</span>
      </div>

      <div v-if="sessionStore.loading" class="list-loading">
        <el-skeleton :rows="3" animated />
      </div>

      <div v-else-if="sessionStore.sessions.length === 0" class="list-empty">
        <el-icon :size="40" color="#d0d0d0"><Message /></el-icon>
        <p>暂无对话</p>
      </div>

      <div v-else class="session-items">
        <div
          v-for="session in sessionStore.sessions"
          :key="session.id"
          class="session-item"
          :class="{ active: session.id === sessionStore.currentSessionId }"
          @click="handleSwitchSession(session.id)"
        >
          <el-icon :size="16" class="item-icon">
            <ChatDotSquare />
          </el-icon>
          <span class="item-title truncate">{{ session.title }}</span>
          <el-icon
            :size="14"
            class="item-delete"
            @click.stop="handleDeleteSession(session.id)"
          >
            <Delete />
          </el-icon>
        </div>
      </div>
    </div>

    <!-- 底部导航 -->
    <div class="bottom-nav">
      <router-link to="/papers" class="nav-item" active-class="nav-active">
        <el-icon :size="18"><FolderOpened /></el-icon>
        <span>论文管理</span>
      </router-link>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Plus, Delete, ChatDotSquare, Message, Document, FolderOpened } from '@element-plus/icons-vue'
import { useSessionStore } from '@/stores/session.store'
import { useChatStore } from '@/stores/chat.store'

const emit = defineEmits<{ toggle: [] }>()

const router = useRouter()
const sessionStore = useSessionStore()
const chatStore = useChatStore()

onMounted(() => {
  sessionStore.fetchSessions()
})

async function handleNewChat() {
  const session = await sessionStore.createSession()
  chatStore.clearMessages()
  router.push('/')
}

function handleSwitchSession(id: string) {
  sessionStore.switchSession(id)
  chatStore.clearMessages()
  chatStore.fetchMessages(id)
  router.push('/')
}

async function handleDeleteSession(id: string) {
  await sessionStore.removeSession(id)
  chatStore.clearMessages()
}
</script>

<style scoped>
.sidebar-content {
  display: flex;
  flex-direction: column;
  height: 100%;
  padding: 12px;
}

.logo-area {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 4px 16px;
}

.logo-icon {
  width: 34px;
  height: 34px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--accent-color);
  color: white;
  border-radius: var(--radius-sm);
}

.logo-text {
  font-size: 1.1rem;
  font-weight: 700;
  color: var(--text-primary);
}

.new-chat-btn {
  margin-bottom: 12px;
}

.btn-new {
  width: 100%;
  height: 44px;
  border-radius: var(--radius-sm);
  font-size: 0.9rem;
}

.session-list {
  flex: 1;
  overflow-y: auto;
  min-height: 0;
}

.list-header {
  padding: 4px 4px 8px;
}

.list-title {
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--text-tertiary);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.list-loading {
  padding: 12px 4px;
}

.list-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 32px 0;
  color: var(--text-tertiary);
  gap: 8px;
}

.list-empty p {
  font-size: 0.85rem;
}

.session-items {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.session-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: background 0.15s;
  position: relative;
}

.session-item:hover {
  background: var(--bg-hover);
}

.session-item.active {
  background: var(--bg-active);
}

.item-icon {
  flex-shrink: 0;
  color: var(--text-tertiary);
}

.item-title {
  flex: 1;
  font-size: 0.875rem;
  color: var(--text-primary);
}

.item-delete {
  flex-shrink: 0;
  color: var(--text-tertiary);
  opacity: 0;
  transition: opacity 0.15s;
}

.session-item:hover .item-delete {
  opacity: 1;
}

.item-delete:hover {
  color: var(--danger-color);
}

.bottom-nav {
  border-top: 1px solid var(--border-color);
  padding-top: 8px;
  margin-top: 8px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: background 0.15s;
  text-decoration: none;
  color: var(--text-primary);
  font-size: 0.875rem;
}

.nav-item:hover {
  background: var(--bg-hover);
}

.nav-active {
  background: var(--bg-active);
  font-weight: 500;
}
</style>
