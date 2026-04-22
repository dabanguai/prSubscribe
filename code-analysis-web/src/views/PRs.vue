<template>
  <div class="prs">
    <a-card title="PR 管理">
      <template #extra>
        <a-space>
          <a-select
            v-model="selectedRepoId"
            placeholder="选择仓库"
            style="width: 200px"
            @change="handleRepoChange"
            allow-clear
          >
            <a-option v-for="repo in repos" :key="repo.id" :value="repo.id">
              {{ repo.name }}
            </a-option>
          </a-select>
          <a-select
            v-model="filterState"
            placeholder="PR状态"
            style="width: 120px"
            @change="handleStateChange"
          >
            <a-option value="open">开放</a-option>
            <a-option value="closed">已关闭</a-option>
            <a-option value="all">全部</a-option>
          </a-select>
          <a-button type="primary" @click="fetchPRs" :loading="loading" :disabled="!selectedRepoId">
            <icon-refresh />
            刷新
          </a-button>
        </a-space>
      </template>

      <div v-if="!selectedRepoId" class="empty-tip">
        <icon-folder />
        <p>请先选择一个仓库查看PR列表</p>
      </div>

      <a-table
        v-else
        :columns="columns"
        :data="prs"
        :loading="loading"
        :pagination="pagination"
        :column-resizable="true"
        @page-change="handlePageChange"
        row-key="number"
      >
        <template #prNumber="{ record }">
          <a-link @click="handleViewDetail(record)">#{{ record.number }}</a-link>
        </template>
        <template #title="{ record }">
          <div class="pr-title">
            <span class="title-text">{{ record.title }}</span>
            <a-tag v-if="record.labels && record.labels.length" size="small" color="arcoblue">
              {{ record.labels[0] }}
            </a-tag>
          </div>
        </template>
        <template #state="{ record }">
          <a-tag :color="getStateColor(record.state)">
            <template #icon>
              <icon-check-circle v-if="record.state === 'merged'" />
              <icon-close-circle v-else-if="record.state === 'closed'" />
              <icon-exclamation-circle v-else />
            </template>
            {{ getStateText(record.state) }}
          </a-tag>
        </template>
        <template #author="{ record }">
          <span>{{ record.user?.login || record.user || '-' }}</span>
        </template>
        <template #branch="{ record }">
          <div class="branch-info">
            <span class="branch">{{ record.base?.ref || '-' }}</span>
            <icon-arrow-right />
            <span class="branch">{{ record.head?.ref || '-' }}</span>
          </div>
        </template>
        <template #createdAt="{ record }">
          {{ formatTime(record.created_at) }}
        </template>
        <template #operations="{ record }">
          <a-space>
            <a-button type="primary" size="small" @click="handleViewDetail(record)">
              <icon-eye />
              详情
            </a-button>
            <a-button
              type="primary"
              status="success"
              size="small"
              @click="handleAnalyze(record)"
              :loading="record.analyzing"
            >
              <icon-thunderbolt />
              分析
            </a-button>
            <a-button size="small" @click="openPRUrl(record)">
              <icon-export />
              Gitee
            </a-button>
          </a-space>
        </template>
      </a-table>
    </a-card>

    <a-drawer
      v-model:visible="detailVisible"
      title="PR 详情"
      :width="640"
      :footer="false"
      unmount-on-close
    >
      <div class="detail-content" v-if="currentPR">
        <a-descriptions :column="1" bordered>
          <a-descriptions-item label="PR 编号">
            #{{ currentPR.number }}
          </a-descriptions-item>
          <a-descriptions-item label="标题">
            {{ currentPR.title }}
          </a-descriptions-item>
          <a-descriptions-item label="状态">
            <a-tag :color="getStateColor(currentPR.state)">
              {{ getStateText(currentPR.state) }}
            </a-tag>
          </a-descriptions-item>
          <a-descriptions-item label="作者">
            {{ currentPR.user?.name || currentPR.user || '-' }}
          </a-descriptions-item>
          <a-descriptions-item label="源分支">
            {{ currentPR.head?.ref || '-' }}
          </a-descriptions-item>
          <a-descriptions-item label="目标分支">
            {{ currentPR.base?.ref || '-' }}
          </a-descriptions-item>
          <a-descriptions-item label="创建时间">
            {{ formatTime(currentPR.created_at) }}
          </a-descriptions-item>
          <a-descriptions-item label="更新时间">
            {{ formatTime(currentPR.updated_at) }}
          </a-descriptions-item>
          <a-descriptions-item label="合并时间" v-if="currentPR.merged_at">
            {{ formatTime(currentPR.merged_at) }}
          </a-descriptions-item>
          <a-descriptions-item label="可合并">
            <a-tag :color="currentPR.mergeable ? 'green' : 'red'">
              {{ currentPR.mergeable ? '是' : '否' }}
            </a-tag>
          </a-descriptions-item>
          <a-descriptions-item label="描述">
            <div class="pr-body">{{ currentPR.body || '无描述' }}</div>
          </a-descriptions-item>
        </a-descriptions>

        <div class="detail-actions">
          <a-button type="primary" status="success" @click="handleAnalyze(currentPR)" :loading="currentPR.analyzing">
            <icon-thunderbolt />
            AI 分析
          </a-button>
          <a-button @click="openPRUrl(currentPR)">
            <icon-export />
            在 Gitee 中查看
          </a-button>
        </div>
      </div>
    </a-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { Message } from '@arco-design/web-vue'
import {
  IconRefresh,
  IconEye,
  IconExport,
  IconThunderbolt,
  IconFolder,
  IconCheckCircle,
  IconCloseCircle,
  IconExclamationCircle,
  IconArrowRight
} from '@arco-design/web-vue/es/icon'
import dayjs from 'dayjs'
import {
  getRepositories,
  getRepositoryPulls,
  getRepositoryPull,
  analyzeRepositoryPR,
  type Repository,
  type PullRequest
} from '../api/repository'

const route = useRoute()
const loading = ref(false)
const repos = ref<Repository[]>([])
const prs = ref<PullRequest[]>([])
const selectedRepoId = ref<string>('')
const filterState = ref<string>('open')
const detailVisible = ref(false)
const currentPR = ref<PullRequest | null>(null)

const pagination = reactive({
  current: 1,
  pageSize: 20,
  total: 0
})

const columns = [
  { title: 'PR', dataIndex: 'number', slotName: 'prNumber', width: 80 },
  { title: '标题', dataIndex: 'title', slotName: 'title', ellipsis: true },
  { title: '状态', dataIndex: 'state', slotName: 'state', width: 100 },
  { title: '作者', dataIndex: 'user', slotName: 'author', width: 100 },
  { title: '分支', slotName: 'branch', width: 180 },
  { title: '创建时间', dataIndex: 'created_at', slotName: 'createdAt', width: 160 },
  { title: '操作', slotName: 'operations', width: 220 }
]

const formatTime = (time: string) => {
  if (!time) return '-'
  return dayjs(time).format('YYYY-MM-DD HH:mm')
}

const getStateColor = (state: string) => {
  const colors: Record<string, string> = {
    open: 'green',
    closed: 'red',
    merged: 'purple'
  }
  return colors[state] || 'gray'
}

const getStateText = (state: string) => {
  const texts: Record<string, string> = {
    open: '开放',
    closed: '已关闭',
    merged: '已合并'
  }
  return texts[state] || state
}

const fetchRepos = async () => {
  try {
    repos.value = await getRepositories(true)
  } catch (error: any) {
    Message.error(error.message || '获取仓库列表失败')
  }
}

const fetchPRs = async () => {
  if (!selectedRepoId.value) return
  
  loading.value = true
  try {
    const result = await getRepositoryPulls(
      selectedRepoId.value,
      filterState.value,
      pagination.current,
      pagination.pageSize
    )
    prs.value = result.data || []
    pagination.total = result.total || 0
  } catch (error: any) {
    Message.error(error.message || '获取PR列表失败')
  } finally {
    loading.value = false
  }
}

const handleRepoChange = () => {
  pagination.current = 1
  fetchPRs()
}

const handleStateChange = () => {
  pagination.current = 1
  fetchPRs()
}

const handlePageChange = (page: number) => {
  pagination.current = page
  fetchPRs()
}

const handleViewDetail = async (record: PullRequest) => {
  if (!selectedRepoId.value) return
  
  try {
    currentPR.value = await getRepositoryPull(selectedRepoId.value, record.number)
    detailVisible.value = true
  } catch (error: any) {
    Message.error(error.message || '获取PR详情失败')
  }
}

const handleAnalyze = async (record: PullRequest) => {
  if (!selectedRepoId.value) return
  
  record.analyzing = true
  try {
    const result = await analyzeRepositoryPR(selectedRepoId.value, record.number)
    Message.success('分析任务已启动')
    if (result.data?.document_url) {
      Message.info(`文档链接: ${result.data.document_url}`)
    }
  } catch (error: any) {
    Message.error(error.message || '分析失败')
  } finally {
    record.analyzing = false
  }
}

const openPRUrl = (record: PullRequest) => {
  if (record.html_url) {
    window.open(record.html_url, '_blank')
  }
}

onMounted(async () => {
  await fetchRepos()
  if (route.query.repoId) {
    selectedRepoId.value = route.query.repoId as string
    fetchPRs()
  }
})
</script>

<style scoped>
.prs {
  padding: 0;
}

.prs :deep(.arco-table) {
  border-radius: 4px;
}

.prs :deep(.arco-table-th) {
  font-weight: 600;
  background-color: var(--color-fill-1);
}

.prs :deep(.arco-table-td) {
  padding: 16px;
  vertical-align: middle;
}

.prs :deep(.arco-table-tr:hover .arco-table-td) {
  background-color: var(--color-fill-1);
}

.empty-tip {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 0;
  color: #86909c;
}

.empty-tip .icon-folder {
  font-size: 48px;
  margin-bottom: 16px;
}

.pr-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.title-text {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.branch-info {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
}

.branch {
  color: #165dff;
}

.detail-content {
  padding: 0 8px;
}

.pr-body {
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 200px;
  overflow-y: auto;
  line-height: 1.6;
}

.detail-actions {
  display: flex;
  gap: 12px;
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid #e5e6e8;
}
</style>
