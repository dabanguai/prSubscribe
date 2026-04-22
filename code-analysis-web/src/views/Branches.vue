<template>
  <div class="branches">
    <a-card title="分支管理">
      <template #extra>
        <a-space>
          <a-select
            v-model="selectedRepoId"
            placeholder="选择仓库"
            style="width: 200px"
            @change="handleRepoChange"
          >
            <a-option v-for="repo in repos" :key="repo.id" :value="repo.id">
              {{ repo.name }}
            </a-option>
          </a-select>
          <a-button type="primary" @click="handleRefresh" :loading="loading">
            <icon-refresh />
            刷新
          </a-button>
        </a-space>
      </template>

      <a-tabs v-model:activeKey="activeTab" @change="handleTabChange">
        <a-tab-pane key="all" tab="所有分支">
          <a-table
            :columns="columns"
            :data="branches"
            :loading="loading"
            :pagination="pagination"
            :column-resizable="true"
            @page-change="handlePageChange"
          >
            <template #isDefault="{ record }">
              <a-tag v-if="record.is_default" color="blue">默认</a-tag>
            </template>
            <template #isProtected="{ record }">
              <a-tag v-if="record.is_protected" color="green">保护</a-tag>
            </template>
            <template #lastCommit="{ record }">
              {{ formatTime(record.commit_date) }}
            </template>
            <template #commitMessage="{ record }">
              <a-tooltip :content="record.commit_message">
                <span class="commit-message">{{ record.commit_message }}</span>
              </a-tooltip>
            </template>
            <template #operations="{ record }">
              <a-space>
                <a-button type="primary" size="small" @click="handleAnalyze(record)" :loading="analyzingBranch === record.name">
                  <icon-play />
                  分析
                </a-button>
                <a-button size="small" @click="handleViewCommits(record)">
                  <icon-history />
                  提交历史
                </a-button>
              </a-space>
            </template>
          </a-table>
        </a-tab-pane>

        <a-tab-pane key="protected" tab="保护分支">
          <a-table
            :columns="columns"
            :data="protectedBranches"
            :loading="loading"
            :pagination="false"
            :column-resizable="true"
          >
            <template #isDefault="{ record }">
              <a-tag v-if="record.is_default" color="blue">默认</a-tag>
            </template>
            <template #isProtected="{ record }">
              <a-tag color="green">保护</a-tag>
            </template>
            <template #lastCommit="{ record }">
              {{ formatTime(record.commit_date) }}
            </template>
            <template #commitMessage="{ record }">
              <a-tooltip :content="record.commit_message">
                <span class="commit-message">{{ record.commit_message }}</span>
              </a-tooltip>
            </template>
            <template #operations="{ record }">
              <a-space>
                <a-button type="primary" size="small" @click="handleAnalyze(record)" :loading="analyzingBranch === record.name">
                  <icon-play />
                  分析
                </a-button>
                <a-button size="small" @click="handleViewCommits(record)">
                  <icon-history />
                  提交历史
                </a-button>
              </a-space>
            </template>
          </a-table>
        </a-tab-pane>

        <a-tab-pane key="stale" tab="过时分支">
          <a-table
            :columns="columns"
            :data="staleBranches"
            :loading="loading"
            :pagination="false"
            :column-resizable="true"
          >
            <template #isDefault="{ record }">
              <a-tag v-if="record.is_default" color="blue">默认</a-tag>
            </template>
            <template #isProtected="{ record }">
              <a-tag v-if="record.is_protected" color="green">保护</a-tag>
            </template>
            <template #lastCommit="{ record }">
              {{ formatTime(record.commit_date) }}
            </template>
            <template #commitMessage="{ record }">
              <a-tooltip :content="record.commit_message">
                <span class="commit-message">{{ record.commit_message }}</span>
              </a-tooltip>
            </template>
            <template #operations="{ record }">
              <a-space>
                <a-button type="primary" size="small" @click="handleAnalyze(record)" :loading="analyzingBranch === record.name">
                  <icon-play />
                  分析
                </a-button>
                <a-button size="small" @click="handleViewCommits(record)">
                  <icon-history />
                  提交历史
                </a-button>
              </a-space>
            </template>
          </a-table>
        </a-tab-pane>

        <a-tab-pane key="prs" tab="Pull Requests">
          <template #extra>
            <a-select v-model="prState" style="width: 120px" @change="fetchPRs">
              <a-option value="open">打开</a-option>
              <a-option value="closed">已关闭</a-option>
              <a-option value="all">全部</a-option>
            </a-select>
          </template>
          <a-table
            :columns="prColumns"
            :data="pullRequests"
            :loading="loadingPRs"
            :pagination="prPagination"
            :column-resizable="true"
            @page-change="handlePRPageChange"
          >
            <template #prNumber="{ record }">
              <a-link :href="record.html_url" target="_blank">
                #{{ record.number }}
              </a-link>
            </template>
            <template #prState="{ record }">
              <a-tag :color="record.state === 'open' ? 'green' : record.merged ? 'purple' : 'red'">
                {{ record.state === 'open' ? '打开' : record.merged ? '已合并' : '已关闭' }}
              </a-tag>
            </template>
            <template #prTitle="{ record }">
              <a-tooltip :content="record.title">
                <span class="pr-title">{{ record.title }}</span>
              </a-tooltip>
            </template>
            <template #prBranch="{ record }">
              <span>{{ record.head.ref }}</span>
              <icon-arrow-right />
              <span>{{ record.base.ref }}</span>
            </template>
            <template #prDate="{ record }">
              {{ formatTime(record.created_at) }}
            </template>
            <template #prOperations="{ record }">
              <a-button 
                type="primary" 
                size="small" 
                @click="handleAnalyzePR(record)"
                :loading="analyzingPR === record.number"
                :disabled="record.state !== 'open' && !record.merged"
              >
                <icon-play />
                分析
              </a-button>
            </template>
          </a-table>
        </a-tab-pane>
      </a-tabs>
    </a-card>

    <a-modal
      v-model:visible="showCommitsModal"
      :title="`提交历史 - ${selectedBranch?.name || ''}`"
      :footer="false"
      width="900px"
    >
      <a-table
        :columns="commitColumns"
        :data="commits"
        :loading="loadingCommits"
        :pagination="commitPagination"
        :column-resizable="true"
        @page-change="handleCommitPageChange"
      >
        <template #message="{ record }">
          <a-tooltip :content="record.message">
            <span class="commit-message">{{ record.message }}</span>
          </a-tooltip>
        </template>
        <template #date="{ record }">
          {{ formatTime(record.date) }}
        </template>
        <template #sha="{ record }">
          <a-link :href="record.html_url" target="_blank">
            {{ record.sha.substring(0, 7) }}
          </a-link>
        </template>
        <template #commitOperations="{ record }">
          <a-button 
            type="text" 
            size="small" 
            @click="handleAnalyzeCommit(record)"
            :loading="analyzingCommit === record.sha"
          >
            <icon-play />
            分析
          </a-button>
        </template>
      </a-table>
    </a-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Message } from '@arco-design/web-vue'
import {
  IconRefresh,
} from '@arco-design/web-vue/es/icon'
import dayjs from 'dayjs'
import {
  getRepositories,
  getRepositoryBranches,
  getRepositoryCommits,
  getRepositoryPulls,
  analyzeRepositoryBranch,
  analyzeRepositoryCommit,
  analyzeRepositoryPR,
  type Repository,
  type Branch,
  type Commit,
  type PullRequest,
} from '../api/repository'

const route = useRoute()
const loading = ref(false)
const selectedRepoId = ref<string>('')
const activeTab = ref('all')
const analyzingBranch = ref<string | null>(null)
const analyzingCommit = ref<string | null>(null)
const analyzingPR = ref<number | null>(null)

const repos = ref<Repository[]>([])
const branches = ref<Branch[]>([])
const pullRequests = ref<PullRequest[]>([])
const prState = ref('open')

const showCommitsModal = ref(false)
const loadingCommits = ref(false)
const loadingPRs = ref(false)
const selectedBranch = ref<Branch | null>(null)
const commits = ref<Commit[]>([])

const pagination = reactive({
  current: 1,
  pageSize: 10,
  total: 0
})

const commitPagination = reactive({
  current: 1,
  pageSize: 10,
  total: 0
})

const prPagination = reactive({
  current: 1,
  pageSize: 10,
  total: 0
})

const columns = [
  { title: '分支名称', dataIndex: 'name', ellipsis: true },
  { title: '最后提交信息', dataIndex: 'commit_message', slotName: 'commitMessage', ellipsis: true },
  { title: '最后提交', dataIndex: 'commit_date', slotName: 'lastCommit' },
  { title: '提交者', dataIndex: 'commit_author' },
  { title: '默认', dataIndex: 'is_default', slotName: 'isDefault', width: 80 },
  { title: '保护', dataIndex: 'is_protected', slotName: 'isProtected', width: 80 },
  { title: '操作', slotName: 'operations', width: 200 }
]

const commitColumns = [
  { title: 'SHA', dataIndex: 'sha', slotName: 'sha', width: 100 },
  { title: '提交信息', dataIndex: 'message', slotName: 'message', ellipsis: true },
  { title: '提交者', dataIndex: 'author', width: 120 },
  { title: '时间', dataIndex: 'date', slotName: 'date', width: 160 },
  { title: '操作', slotName: 'commitOperations', width: 80 }
]

const prColumns = [
  { title: '编号', dataIndex: 'number', slotName: 'prNumber', width: 80 },
  { title: '状态', dataIndex: 'state', slotName: 'prState', width: 100 },
  { title: '标题', dataIndex: 'title', slotName: 'prTitle', ellipsis: true },
  { title: '分支', slotName: 'prBranch', width: 200 },
  { title: '作者', dataIndex: 'user', width: 120 },
  { title: '创建时间', dataIndex: 'created_at', slotName: 'prDate', width: 160 },
  { title: '操作', slotName: 'prOperations', width: 100 }
]

const protectedBranches = computed(() =>
  branches.value.filter(b => b.is_protected)
)

const staleBranches = computed(() =>
  branches.value.filter(b => {
    if (!b.commit_date) return false
    const lastCommitTime = dayjs(b.commit_date)
    const daysDiff = dayjs().diff(lastCommitTime, 'day')
    return daysDiff > 30
  })
)

const formatTime = (time: string) => {
  if (!time) return '-'
  return dayjs(time).format('YYYY-MM-DD HH:mm')
}

const fetchRepos = async () => {
  try {
    repos.value = await getRepositories(true)
    if (repos.value.length > 0 && !selectedRepoId.value) {
      selectedRepoId.value = repos.value[0].id
      await fetchBranches()
    }
  } catch (error: any) {
    Message.error(error.message || '获取仓库列表失败')
  }
}

const fetchBranches = async () => {
  if (!selectedRepoId.value) return
  
  loading.value = true
  try {
    const result = await getRepositoryBranches(selectedRepoId.value)
    branches.value = result.data
    pagination.total = result.total
  } catch (error: any) {
    Message.error(error.message || '获取分支列表失败')
  } finally {
    loading.value = false
  }
}

const fetchPRs = async (page: number = 1) => {
  if (!selectedRepoId.value) return
  
  loadingPRs.value = true
  try {
    const result = await getRepositoryPulls(selectedRepoId.value, prState.value, page, 10)
    pullRequests.value = result.data
    prPagination.total = result.total
    prPagination.current = page
  } catch (error: any) {
    Message.error(error.message || '获取PR列表失败')
  } finally {
    loadingPRs.value = false
  }
}

const fetchCommits = async (branch: string, page: number = 1) => {
  if (!selectedRepoId.value) return
  
  loadingCommits.value = true
  try {
    const result = await getRepositoryCommits(selectedRepoId.value, branch, page, 10)
    commits.value = result.data
    commitPagination.total = result.total
    commitPagination.current = page
  } catch (error: any) {
    Message.error(error.message || '获取提交历史失败')
  } finally {
    loadingCommits.value = false
  }
}

const handleRefresh = () => {
  if (activeTab.value === 'prs') {
    fetchPRs()
  } else {
    fetchBranches()
  }
}

const handleRepoChange = () => {
  pagination.current = 1
  prPagination.current = 1
  if (activeTab.value === 'prs') {
    fetchPRs()
  } else {
    fetchBranches()
  }
}

const handleTabChange = (key: string) => {
  if (key === 'prs') {
    fetchPRs()
  }
  pagination.current = 1
}

const handlePageChange = (page: number) => {
  pagination.current = page
}

const handlePRPageChange = (page: number) => {
  fetchPRs(page)
}

const handleCommitPageChange = (page: number) => {
  if (selectedBranch.value) {
    fetchCommits(selectedBranch.value.name, page)
  }
}

const handleAnalyze = async (record: Branch) => {
  if (!selectedRepoId.value) return
  
  analyzingBranch.value = record.name
  try {
    const result = await analyzeRepositoryBranch(selectedRepoId.value, record.name)
    Message.success(`分析任务已启动，分析ID: ${result.data.id}`)
    if (result.data.document_url) {
      Message.success(`分析报告: ${result.data.document_url}`)
    }
  } catch (error: any) {
    Message.error(error.message || '触发分析失败')
  } finally {
    analyzingBranch.value = null
  }
}

const handleAnalyzeCommit = async (record: Commit) => {
  if (!selectedRepoId.value) return
  
  analyzingCommit.value = record.sha
  try {
    const result = await analyzeRepositoryCommit(selectedRepoId.value, record.sha)
    Message.success(`提交分析任务已启动，分析ID: ${result.data.id}`)
    if (result.data.document_url) {
      Message.success(`分析报告: ${result.data.document_url}`)
    }
  } catch (error: any) {
    Message.error(error.message || '分析提交失败')
  } finally {
    analyzingCommit.value = null
  }
}

const handleAnalyzePR = async (record: PullRequest) => {
  if (!selectedRepoId.value) return
  
  analyzingPR.value = record.number
  try {
    const result = await analyzeRepositoryPR(selectedRepoId.value, record.number)
    Message.success(`PR分析任务已启动，分析ID: ${result.data.id}`)
    if (result.data.document_url) {
      Message.success(`分析报告: ${result.data.document_url}`)
    }
  } catch (error: any) {
    Message.error(error.message || '分析PR失败')
  } finally {
    analyzingPR.value = null
  }
}

const handleViewCommits = async (record: Branch) => {
  selectedBranch.value = record
  showCommitsModal.value = true
  await fetchCommits(record.name)
}

watch(selectedRepoId, () => {
  if (activeTab.value === 'prs') {
    fetchPRs()
  }
})

onMounted(async () => {
  await fetchRepos()
  if (route.query.repoId) {
    selectedRepoId.value = route.query.repoId as string
    handleRepoChange(selectedRepoId.value)
  }
})
</script>

<style scoped>
.branches {
  padding: 0;
}

.branches :deep(.arco-table) {
  border-radius: 4px;
}

.branches :deep(.arco-table-th) {
  font-weight: 600;
  background-color: var(--color-fill-1);
}

.branches :deep(.arco-table-td) {
  padding: 16px;
  vertical-align: middle;
}

.branches :deep(.arco-table-tr:hover .arco-table-td) {
  background-color: var(--color-fill-1);
}

.commit-message {
  display: inline-block;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.pr-title {
  display: inline-block;
  max-width: 300px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
