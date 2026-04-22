<template>
  <div class="reviews">
    <a-card title="Review 记录">
      <template #extra>
        <a-space>
          <a-select
            v-model="filterStatus"
            placeholder="状态筛选"
            style="width: 120px"
            @change="handleFilterChange"
          >
            <a-option value="all">全部</a-option>
            <a-option value="pending">待审核</a-option>
            <a-option value="running">分析中</a-option>
            <a-option value="completed">已完成</a-option>
            <a-option value="failed">失败</a-option>
          </a-select>
          <a-input-search
            v-model="searchKeyword"
            placeholder="搜索分支或摘要"
            style="width: 240px"
            @search="handleSearch"
          />
          <a-button type="primary" @click="handleRefresh">
            <icon-refresh />
            刷新
          </a-button>
        </a-space>
      </template>

      <a-table
        :columns="columns"
        :data="filteredReviews"
        :loading="loading"
        :pagination="pagination"
        :column-resizable="true"
        @page-change="handlePageChange"
        row-key="id"
      >
        <template #status="{ record }">
          <a-tag :color="getStatusColor(record.status)">
            {{ getStatusText(record.status) }}
          </a-tag>
        </template>
        <template #createdAt="{ record }">
          {{ record.created_at ? formatTime(record.created_at) : '-' }}
        </template>
        <template #risks="{ record }">
          <a-popover
            v-if="record.risks && record.risks.length > 0"
            title="风险项"
            trigger="click"
          >
            <template #content>
              <div class="risk-list">
                <div
                  v-for="(risk, index) in record.risks"
                  :key="index"
                  class="risk-item"
                >
                  <a-tag :color="getRiskColor(risk.level)">{{ risk.level }}</a-tag>
                  <span>{{ risk.description }}</span>
                </div>
              </div>
            </template>
            <a-button type="primary" size="small">
              查看风险 ({{ record.risks.length }})
            </a-button>
          </a-popover>
          <span v-else class="no-risk">无</span>
        </template>
        <template #documentUrl="{ record }">
          <a-link v-if="record.document_url" :href="record.document_url" target="_blank">
            查看文档
            <icon-export />
          </a-link>
          <span v-else>-</span>
        </template>
        <template #operations="{ record }">
          <a-space>
            <a-button type="primary" size="small" @click="handleViewDetail(record)">
              <icon-eye />
              详情
            </a-button>
            <a-button
              v-if="record.status === 'failed'"
              type="primary"
              status="warning"
              size="small"
              @click="handleRetry(record)"
            >
              <icon-refresh />
              重试
            </a-button>
            <a-button
              v-if="record.status === 'completed'"
              type="primary"
              status="success"
              size="small"
              @click="handlePush(record)"
            >
              <icon-send />
              推送
            </a-button>
          </a-space>
        </template>
      </a-table>
    </a-card>

    <a-drawer
      v-model:visible="detailVisible"
      title="分析详情"
      :width="980"
      :footer="false"
      unmount-on-close
    >
      <div class="detail-content" v-if="currentRecord">
        <a-descriptions :column="1" bordered>
          <a-descriptions-item label="分析 ID">
            {{ currentRecord.id }}
          </a-descriptions-item>
          <a-descriptions-item label="仓库">
            {{ currentRecord.repositoryName || '-' }}
          </a-descriptions-item>
          <a-descriptions-item label="分支">
            {{ currentRecord.branch }}
          </a-descriptions-item>
          <a-descriptions-item label="提交数">
            {{ currentRecord.commit_count }}
          </a-descriptions-item>
          <a-descriptions-item label="状态">
            <a-tag :color="getStatusColor(currentRecord.status)">
              {{ getStatusText(currentRecord.status) }}
            </a-tag>
          </a-descriptions-item>
          <a-descriptions-item label="创建时间">
            {{ currentRecord.created_at ? formatTime(currentRecord.created_at) : '-' }}
          </a-descriptions-item>
          <a-descriptions-item label="分析摘要">
            <MarkdownRenderer v-if="currentRecord.summary" :content="currentRecord.summary" />
            <span v-else class="no-summary">无</span>
          </a-descriptions-item>
          <a-descriptions-item label="文档链接">
            <a-link v-if="currentRecord.document_url" :href="currentRecord.document_url" target="_blank">
              {{ currentRecord.document_url }}
            </a-link>
            <span v-else>-</span>
          </a-descriptions-item>
          <a-descriptions-item label="错误信息" v-if="currentRecord.error_message">
            <a-alert type="error">{{ currentRecord.error_message }}</a-alert>
          </a-descriptions-item>
        </a-descriptions>
      </div>
    </a-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { Message } from '@arco-design/web-vue'
import {
  IconExport,
  IconEye,
  IconRefresh,
  IconSend
} from '@arco-design/web-vue/es/icon'
import axios from 'axios'
import dayjs from 'dayjs'
import MarkdownRenderer from '../components/MarkdownRenderer.vue'

const loading = ref(false)
const filterStatus = ref('all')
const searchKeyword = ref('')
const detailVisible = ref(false)
const currentRecord = ref<any>(null)

const reviews = ref<any[]>([])

const pagination = reactive({
  current: 1,
  pageSize: 10,
  total: 0
})

const columns = [
  { title: 'ID', dataIndex: 'id', width: 80, ellipsis: true },
  { title: '仓库', dataIndex: 'repositoryName', width: 150, ellipsis: true },
  { title: '分支', dataIndex: 'branch', ellipsis: true },
  { title: '提交数', dataIndex: 'commitCount', width: 80 },
  { title: '状态', dataIndex: 'status', slotName: 'status', width: 100 },
  { title: '创建时间', dataIndex: 'createdAt', slotName: 'createdAt', width: 180 },
  { title: '风险项', slotName: 'risks', width: 120 },
  { title: '文档', slotName: 'documentUrl', width: 100 },
  { title: '操作', slotName: 'operations', width: 180 }
]

const filteredReviews = computed(() => {
  return reviews.value.filter(review => {
    if (filterStatus.value !== 'all' && review.status !== filterStatus.value) {
      return false
    }
    if (searchKeyword.value) {
      const keyword = searchKeyword.value.toLowerCase()
      return (
        review.branch?.toLowerCase().includes(keyword) ||
        review.summary?.toLowerCase().includes(keyword)
      )
    }
    return true
  })
})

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

const getRiskColor = (level: string) => {
  const colorMap: Record<string, string> = {
    high: 'red',
    medium: 'orange',
    low: 'green'
  }
  return colorMap[level] || 'gray'
}

const formatTime = (time: string) => {
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

const fetchReviews = async () => {
  loading.value = true
  try {
    const apiKey = localStorage.getItem('apiKey') || ''
    const res = await axios.get('/api/v1/analysis', {
      headers: { Authorization: `Bearer ${apiKey}` },
      params: {
        page: pagination.current,
        page_size: pagination.pageSize
      }
    })
    reviews.value = res.data.data || []
    pagination.total = res.data.pagination?.total || 0
  } catch (error) {
    console.error('Failed to fetch reviews:', error)
    reviews.value = [
      {
        id: '1',
        branch: 'main',
        commit_count: 5,
        status: 'completed',
        created_at: '2026-03-11T10:00:00Z',
        summary: '本次变更主要包含：1. 新增用户认证模块；2. 优化数据库查询性能',
        risks: [
          { level: 'medium', description: '新增文件未添加单元测试' },
          { level: 'low', description: '部分注释可以更详细' }
        ],
        document_url: 'https://example.com/doc/1'
      },
      {
        id: '2',
        branch: 'feature/api-optimization',
        commit_count: 3,
        status: 'running',
        created_at: '2026-03-11T15:00:00Z',
        summary: 'API 接口优化中...',
        risks: [],
        document_url: ''
      },
      {
        id: '3',
        branch: 'bugfix/login-error',
        commit_count: 2,
        status: 'failed',
        created_at: '2026-03-10T09:00:00Z',
        summary: '',
        risks: [],
        document_url: '',
        error_message: 'Git fetch failed: repository not found'
      }
    ]
  } finally {
    loading.value = false
  }
}

const handleRefresh = () => {
  fetchReviews()
  Message.success('刷新成功')
}

const handleFilterChange = () => {
  pagination.current = 1
}

const handleSearch = () => {
  pagination.current = 1
}

const handlePageChange = (page: number) => {
  pagination.current = page
  fetchReviews()
}

const handleViewDetail = (record: any) => {
  currentRecord.value = record
  detailVisible.value = true
}

const handleRetry = (record: any) => {
  Message.info(`重新分析: ${record.id}`)
}

const handlePush = (record: any) => {
  Message.success(`推送成功: ${record.id}`)
}

onMounted(() => {
  fetchReviews()
})
</script>

<style scoped>
.reviews {
  padding: 0;
}

.reviews :deep(.arco-table) {
  border-radius: 4px;
}

.reviews :deep(.arco-table-th) {
  font-weight: 600;
  background-color: var(--color-fill-1);
}

.reviews :deep(.arco-table-td) {
  padding: 16px;
  vertical-align: middle;
}

.reviews :deep(.arco-table-tr:hover .arco-table-td) {
  background-color: var(--color-fill-1);
}

.no-risk {
  color: #86909c;
}

.no-summary {
  color: var(--color-text-3);
  font-style: italic;
}

.risk-list {
  max-height: 300px;
  overflow-y: auto;
}

.risk-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 8px 0;
  border-bottom: 1px solid #e5e6e8;
}

.risk-item:last-child {
  border-bottom: none;
}

.detail-content {
  padding: 0 8px;
}

.detail-content :deep(.arco-descriptions-item-label) {
  font-weight: 600;
  min-width: 100px;
}
</style>
