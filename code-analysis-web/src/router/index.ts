import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    children: [
      {
        path: '',
        redirect: '/dashboard'
      },
      {
        path: '/dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '仪表盘' }
      },
      {
        path: '/config',
        name: 'Config',
        component: () => import('@/views/Config.vue'),
        meta: { title: '配置管理' }
      },
      {
        path: '/repos',
        name: 'Repos',
        component: () => import('@/views/Repos.vue'),
        meta: { title: '仓库列表' }
      },
      {
        path: '/prs',
        name: 'PRs',
        component: () => import('@/views/PRs.vue'),
        meta: { title: 'PR 管理' }
      },
      {
        path: '/branches',
        name: 'Branches',
        component: () => import('@/views/Branches.vue'),
        meta: { title: '分支管理' }
      },
      {
        path: '/logs',
        name: 'Logs',
        component: () => import('@/views/Logs.vue'),
        meta: { title: '运行日志' }
      },
      {
        path: '/reviews',
        name: 'Reviews',
        component: () => import('@/views/Reviews.vue'),
        meta: { title: 'Review 记录' }
      }
    ]
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { title: '登录' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const title = to.meta.title as string
  if (title) {
    document.title = `${title} - Code Analysis Platform`
  }
  next()
})

export default router
