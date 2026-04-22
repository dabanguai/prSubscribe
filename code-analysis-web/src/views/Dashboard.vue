<template>
  <div class="dashboard">
    <a-row :gutter="[16, 16]">
      <a-col :xs="24" :sm="12" :md="6">
        <a-card class="stat-card">
          <a-statistic
            title="仓库总数"
            :value="stats.totalRepos"
            :prefix="h(IconFolder)"
          />
        </a-card>
      </a-col>
      <a-col :xs="24" :sm="12" :md="6">
        <a-card class="stat-card">
          <a-statistic
            title="分支总数"
            :value="stats.totalBranches"
            :prefix="h(IconBranch)"
          />
        </a-card>
      </a-col>
      <a-col :xs="24" :sm="12" :md="6">
        <a-card class="stat-card">
          <a-statistic
            title="今日分析"
            :value="stats.todayAnalysis"
            :prefix="h(IconAnalysis)"
          />
        </a-card>
      </a-col>
      <a-col :xs="24" :sm="12" :md="6">
        <a-card class="stat-card">
          <a-statistic
            title="待审核"
            :value="stats.pendingReview"
            :prefix="h(IconClockCircle)"
          />
        </a-card>
      </a-col>
    </a-row>

    <a-row :gutter="[16, 16]" style="margin-top: 16px">
      <a-col :xs="24" :lg="12">
        <a-card title="最近分析记录" class="recent-card">
          <template #extra>
            <a-link @click="router.push('/reviews')">查看全部</a-link>
          </template>
          <a-table
            :columns="recentColumns"
            :data="recentRecords"
            :pagination="false"
            size="small"
          >
            <template #status="{ record }">
              <a-tag :color="getStatusColor(record.status)">
                {{ getStatusText(record.status) }}
              </a-tag>
            </template>
          </a-table>
        </a-card>
      </a-col>
      <a-col :xs="24" :lg="12">
        <a-card title="系统状态" class="system-card">
          <a-descriptions :column="1" bordered size="small">
            <a-descriptions-item label="API 服务">
              <a-tag :color="systemStatus.api ? 'green' : 'red'">
                {{ systemStatus.api ? '运行中' : '停止' }}
              </a-tag>
            </a-descriptions-item>
            <a-descriptions-item label="数据库">
              <a-tag :color="systemStatus.database ? 'green' : 'red'">
                {{ systemStatus.database ? '正常' : '异常' }}
              </a-tag>
            </a-descriptions-item>
            <a-descriptions-item label="定时任务">
              <a-tag :color="systemStatus.scheduler ? 'green' : 'red'">
                {{ systemStatus.scheduler ? '运行中' : '停止' }}
              </a-tag>
            </a-descriptions-item>
            <a-descriptions-item label="飞书 MCP">
              <a-tag :color="systemStatus.feishuMcp ? 'green' : 'gray'">
                {{ systemStatus.feishuMcp ? '已连接' : '未连接' }}
              </a-tag>
            </a-descriptions-item>
            <a-descriptions-item label="运行时间">
              {{ systemStatus.uptime }}
            </a-descriptions-item>
            <a-descriptions-item label="版本">
              v1.0.0
            </a-descriptions-item>
          </a-descriptions>
        </a-card>
      </a-col>
    </a-row>
  </div>
</template>

<script setup lang="ts">
import { ref, h, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { IconFolder, IconBranch, IconClockCircle } from '@arco-design/web-vue/es/icon'
import axios from 'axios'
import dayjs from 'dayjs'
import { log } from 'console'

const router = useRouter()

const IconAnalysis = {
  render() {
    return h('svg', {
      viewBox: '0 0 24 24',
      width: '1em',
      height: '1em',
      fill: 'currentColor'
    }, [
      h('path', {
        d: 'M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01'
      })
    ])
  }
}

const stats = ref({
  totalRepos: 0,
  totalBranches: 0,
  todayAnalysis: 0,
  pendingReview: 0
})

const systemStatus = ref({
  api: false,
  database: false,
  scheduler: false,
  feishuMcp: false,
  uptime: '-'
})

const recentRecords = ref<any[]>([])

const recentColumns = [
  { title: '分支', dataIndex: 'branch', ellipsis: true },
  { title: '提交数', dataIndex: 'commitCount' },
  { title: '状态', dataIndex: 'status', slotName: 'status' },
  { title: '时间', dataIndex: 'createdAt' }
]

const getStatusColor = (status: string) => {
  const colorMap: Record<string, string> = {
    pending: 'orange',
    running: 'blue',
    completed: 'green',
    failed: 'red'
  }
  return colorMap[status] || 'gray'
}

const getStatusText = (status: string) => {
  const textMap: Record<string, string> = {
    pending: '待处理',
    running: '分析中',
    completed: '已完成',
    failed: '失败'
  }
  return textMap[status] || status
}

const fetchDashboardData = async () => {
  try {
    const healthRes = await axios.get('/api/health')
    const health = healthRes.data

    systemStatus.value = {
      api: health.status === 'healthy',
      database: health.checks?.database === 'ok',
      scheduler: true,
      feishuMcp: health.checks?.feishu_mcp === 'initialized',
      uptime: formatUptime(health.uptime)
    }
    
    const repoRes = await axios.get('/api/v1/repositories')    
    const repoCount = repoRes.data?.length || 0

    // // 获取所有分支
    // const branchRes = await axios.get('/api/v1/branches')
    // const branchCount = branchRes.data.data?.length || 0

    const recordsRes = await axios.get('/api/v1/analysis?page=1&page_size=5', {
      headers: { Authorization: `Bearer ${localStorage.getItem('apiKey') || ''}` }
    })
    recentRecords.value = (recordsRes.data.data || []).map((item: any) => ({
      ...item,
      createdAt: item.created_at ? dayjs(item.created_at).format('MM-DD HH:mm') : '-'
    }))

    stats.value = {
      totalRepos: repoCount,
      totalBranches: 0,
      // totalBranches: branchCount,
      todayAnalysis: recentRecords.value.length,
      pendingReview: recentRecords.value.filter(r => r.status === 'pending').length
    }
  } catch (error) {
    console.error('Failed to fetch dashboard data:', error)
  }
}

const formatUptime = (seconds: number) => {
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  return `${hours}小时${minutes}分钟`
}

onMounted(() => {
  fetchDashboardData()
})
</script>

<style scoped>
.dashboard {
  padding: 0;
}

.stat-card {
  border-radius: 8px;
}

.stat-card :deep(.arco-statistic-title) {
  font-size: 14px;
  color: #86909c;
}

.stat-card :deep(.arco-statistic-content-value) {
  font-size: 28px;
  font-weight: 600;
}

.recent-card,
.system-card {
  height: 100%;
  border-radius: 8px;
}
</style>
