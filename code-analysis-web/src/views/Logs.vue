<template>
  <div class="logs">
    <a-card title="运行日志">
      <template #extra>
        <a-space>
          <a-select
            v-model="logType"
            placeholder="日志类型"
            style="width: 120px"
            @change="fetchLogs"
          >
            <a-option value="all">全部</a-option>
            <a-option value="app">应用日志</a-option>
            <a-option value="error">错误日志</a-option>
          </a-select>
          <a-select
            v-model="logLevel"
            placeholder="日志级别"
            style="width: 120px"
            @change="fetchLogs"
          >
            <a-option value="all">全部</a-option>
            <a-option value="INFO">INFO</a-option>
            <a-option value="WARNING">WARNING</a-option>
            <a-option value="ERROR">ERROR</a-option>
          </a-select>
          <a-input-number
            v-model="logLines"
            :min="50"
            :max="1000"
            :step="50"
            style="width: 100px"
            placeholder="行数"
          />
          <a-button type="primary" @click="fetchLogs" :loading="loading">
            <icon-refresh />
            刷新
          </a-button>
        </a-space>
      </template>

      <div class="log-container">
        <div class="log-header">
          <a-checkbox v-model="autoRefresh" @change="handleAutoRefresh">
            自动刷新
          </a-checkbox>
          <a-input-number
            v-model="refreshInterval"
            :min="3"
            :max="60"
            :step="1"
            style="width: 80px; margin-left: 8px"
            :disabled="!autoRefresh"
          />
          <span style="margin-left: 8px">秒</span>
          <span class="log-count">共 {{ logs.length }} 条</span>
        </div>

        <div class="log-content" ref="logContainer">
          <div
            v-for="(log, index) in logs"
            :key="index"
            class="log-item"
            :class="`log-level-${log.level.toLowerCase()}`"
          >
            <span class="log-time">{{ log.time }}</span>
            <span class="log-level" :class="`level-${log.level.toLowerCase()}`">
              {{ log.level }}
            </span>
            <span class="log-source" :style="{ width: '250px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }">{{ log.source }}</span>
            <span class="log-message" :style="{ marginLeft: '120px' }">{{ log.message }}</span>
          </div>
          <div v-if="logs.length === 0 && !loading" class="log-empty">
            暂无日志数据
          </div>
        </div>
      </div>
    </a-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { Message } from '@arco-design/web-vue'
import {
  IconRefresh
} from '@arco-design/web-vue/es/icon'

interface LogEntry {
  time: string
  level: string
  source: string
  message: string
}

const logType = ref('all')
const logLevel = ref('all')
const logLines = ref(200)
const autoRefresh = ref(false)
const refreshInterval = ref(5)
const logContainer = ref<HTMLElement | null>(null)
const loading = ref(false)
let refreshTimer: ReturnType<typeof setInterval> | null = null

const logs = ref<LogEntry[]>([])

const fetchLogs = async () => {
  loading.value = true
  try {
    const params = new URLSearchParams({
      log_type: logType.value,
      level: logLevel.value,
      lines: logLines.value.toString()
    })
    
    const response = await fetch(`/api/v1/logs?${params}`)
    if (response.ok) {
      const data = await response.json()
      logs.value = data.logs || []
      scrollToBottom()
    } else {
      Message.error('获取日志失败')
    }
  } catch (error) {
    console.error('Failed to fetch logs:', error)
    Message.error('获取日志失败')
  } finally {
    loading.value = false
  }
}

const handleAutoRefresh = () => {
  if (autoRefresh.value) {
    startAutoRefresh()
  } else {
    stopAutoRefresh()
  }
}

const startAutoRefresh = () => {
  stopAutoRefresh()
  refreshTimer = setInterval(() => {
    fetchLogs()
  }, refreshInterval.value * 1000)
}

const stopAutoRefresh = () => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
}

const scrollToBottom = () => {
  nextTick(() => {
    if (logContainer.value) {
      logContainer.value.scrollTop = logContainer.value.scrollHeight
    }
  })
}

onMounted(() => {
  fetchLogs()
})

onUnmounted(() => {
  stopAutoRefresh()
})
</script>

<style scoped>
.logs {
  padding: 0;
}

.log-container {
  border: 1px solid #e5e6e8;
  border-radius: 4px;
}

.log-header {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  background: #f7f8fa;
  border-bottom: 1px solid #e5e6e8;
}

.log-count {
  margin-left: auto;
  color: #86909c;
  font-size: 14px;
}

.log-content {
  height: 75vh;
  overflow-y: auto;
  background: #1e1e1e;
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 13px;
  padding: 12px;
}

.log-item {
  display: grid;
  grid-template-columns: 180px 70px 120px 1fr;
  gap: 12px;
  padding: 6px 8px;
  color: #d4d4d4;
  line-height: 1.6;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}

.log-item:hover {
  background: rgba(255, 255, 255, 0.05);
}

.log-time {
  color: #858585;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.log-level {
  text-align: center;
  padding: 2px 6px;
  border-radius: 3px;
  font-weight: 600;
  font-size: 11px;
  height: fit-content;
}

.level-info {
  background: #0db4ff20;
  color: #0db4ff;
}

.level-warning {
  background: #ffc10720;
  color: #ffc107;
}

.level-error {
  background: #ff4d4f20;
  color: #ff4d4f;
}

.level-debug {
  background: #88888820;
  color: #888888;
}

.log-source {
  color: #9cdcfe;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.log-message {
  color: #d4d4d4;
  word-break: break-word;
  overflow-wrap: break-word;
  white-space: pre-wrap;
}

.log-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #86909c;
  font-size: 14px;
}
</style>
