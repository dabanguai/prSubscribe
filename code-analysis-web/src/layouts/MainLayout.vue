<template>
  <a-layout class="main-layout">
    <a-layout-sider
      v-model:collapsed="collapsed"
      :trigger="null"
      collapsible
      :width="220"
      :collapsed-width="80"
    >
      <div class="logo">
          <img v-if="!collapsed" src="@/assets/logo.svg" alt="logo" />
          <span v-if="!collapsed" class="title">代码分析平台</span>
          <span v-else class="title-mini">代码</span>
        </div>
      <a-menu
        v-model:selected-keys="selectedKeys"
        mode="inline"
        theme="light"
      >
        <a-menu-item key="dashboard" @click="router.push('/dashboard')">
          <icon-dashboard />
          <span>仪表盘</span>
        </a-menu-item>
        <a-menu-item key="config" @click="router.push('/config')">
          <icon-settings />
          <span>配置管理</span>
        </a-menu-item>
        <a-menu-item key="repos" @click="router.push('/repos')">
          <icon-folder />
          <span>仓库列表</span>
        </a-menu-item>
        <a-menu-item key="prs" @click="router.push('/prs')">
          <icon-code-square />
          <span>PR 管理</span>
        </a-menu-item>
        <a-menu-item key="branches" @click="router.push('/branches')">
          <icon-code-block />
          <span>分支管理</span>
        </a-menu-item>
        <a-menu-item key="reviews" @click="router.push('/reviews')">
          <icon-history />
          <span>Review 记录</span>
        </a-menu-item>
        <a-menu-item key="logs" @click="router.push('/logs')">
          <icon-file />
          <span>运行日志</span>
        </a-menu-item>
      </a-menu>
    </a-layout-sider>
    <a-layout>
      <a-layout-header class="header">
        <div class="header-left">
          <a-button type="text" @click="collapsed = !collapsed">
            <icon-menu-fold v-if="!collapsed" />
            <icon-menu-unfold v-else />
          </a-button>
          <a-breadcrumb class="breadcrumb">
            <a-breadcrumb-item>{{ currentRoute?.meta?.title || '' }}</a-breadcrumb-item>
          </a-breadcrumb>
        </div>
        <div class="header-right">
          <a-dropdown>
            <a-button type="text">
              <icon-user />
              <span>管理员</span>
              <icon-down />
            </a-button>
            <template #content>
              <a-doption>
                <icon-settings />
                <span>系统设置</span>
              </a-doption>
              <a-doption @click="handleLogout">
                <icon-export />
                <span>退出登录</span>
              </a-doption>
            </template>
          </a-dropdown>
        </div>
      </a-layout-header>
      <a-layout-content class="content">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </a-layout-content>
    </a-layout>
  </a-layout>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import {
  IconMenuFold,
  IconMenuUnfold,
  IconUser,
  IconDown,
  IconSettings,
  IconDriveFile,
  IconExport,
  IconDashboard,
  IconApps,
  IconCodeBlock,
  IconCodeSquare,
  IconHistory,
  IconFile,
  IconFolder
} from '@arco-design/web-vue/es/icon'

const router = useRouter()
const route = useRoute()

const collapsed = ref(false)
const selectedKeys = computed(() => [route.name?.toString().toLowerCase() || ''])
const currentRoute = computed(() => route)

const handleLogout = () => {
  router.push('/login')
}
</script>

<style scoped>
.main-layout {
  width: 100%;
  height: 100vh;
}

.logo {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 16px;
  background: rgba(255, 255, 255, 0.1);
}

.logo img {
  width: 32px;
  height: 32px;
}

.logo .title {
  font-size: 16px;
  font-weight: 600;
  color: #fff;
}

.logo .title-mini {
  font-size: 14px;
  font-weight: 600;
  color: #fff;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 24px;
  background: #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.breadcrumb {
  font-size: 14px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.content {
  margin: 24px;
  padding: 24px;
  background: #fff;
  border-radius: 8px;
  min-height: calc(100vh - 64px - 48px);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
