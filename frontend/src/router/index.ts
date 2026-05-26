/**
 * 路由配置
 *
 * 页面:
 *   /           → HomeView  (主聊天页面)
 *   /papers     → PapersView (论文管理)
 *   /sessions   → SessionsView (会话历史)
 */

import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'home',
      component: () => import('@/views/HomeView.vue'),
    },
    {
      path: '/papers',
      name: 'papers',
      component: () => import('@/views/PapersView.vue'),
    },
    {
      path: '/sessions',
      name: 'sessions',
      component: () => import('@/views/SessionsView.vue'),
    },
  ],
})

export default router
