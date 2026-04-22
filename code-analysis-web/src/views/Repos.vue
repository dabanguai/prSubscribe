<template>
  <div class="repos">
    <a-card title="仓库列表">
      <template #extra>
        <a-space>
          <a-button type="primary" @click="handleRefresh">
            <icon-refresh />
            刷新
          </a-button>
          <a-button type="primary" status="success" @click="showAddModal = true">
            <icon-plus />
            添加仓库
          </a-button>
        </a-space>
      </template>

      <a-table
        :columns="columns"
        :data="repos"
        :loading="loading"
        :pagination="pagination"
        :column-resizable="true"
        @page-change="handlePageChange"
      >
        <template #status="{ record }">
          <a-tag :color="record.is_active ? 'green' : 'gray'">
            {{ record.is_active ? '活跃' : '休眠' }}
          </a-tag>
        </template>
        <template #syncStatus="{ record }">
          <a-tag :color="getSyncStatusColor(record.sync_status)">
            {{ getSyncStatusText(record.sync_status) }}
          </a-tag>
        </template>
        <template #lastAnalysis="{ record }">
          {{ record.last_analysis_at ? formatTime(record.last_analysis_at) : '从未分析' }}
        </template>
        <template #operations="{ record }">
          <a-space>
            <a-button type="primary" size="small" @click="handleSync(record)">
              <icon-sync />
              同步
            </a-button>
            <a-button size="small" @click="handleView(record)">
              <icon-eye />
              查看
            </a-button>
            <a-button size="small" status="danger" @click="handleDelete(record)">
              <icon-delete />
            </a-button>
          </a-space>
        </template>
      </a-table>
    </a-card>

    <a-modal
      v-model:visible="showAddModal"
      title="添加仓库"
      @ok="handleAdd"
      @cancel="resetAddForm"
    >
      <a-form :model="addForm" :label-col="{ span: 6 }" layout="horizontal">
        <a-form-item label="仓库名称" required>
          <a-input v-model="addForm.name" placeholder="请输入仓库名称" />
        </a-form-item>
        <a-form-item label="仓库地址" required>
          <a-input v-model="addForm.url" placeholder="请输入仓库地址" />
        </a-form-item>
        <a-form-item label="默认分支">
          <a-input v-model="addForm.default_branch" placeholder="默认使用main分支" />
        </a-form-item>
        <a-form-item label="描述">
          <a-textarea v-model="addForm.description" placeholder="请输入仓库描述" />
        </a-form-item>
      </a-form>
    </a-modal>

    <a-drawer
      v-model:visible="detailVisible"
      :title="`仓库详情 - ${currentRepo?.name || ''}`"
      :width="640"
      :footer="false"
      unmount-on-close
    >
      <div v-if="detailLoading" class="detail-loading">
        <a-spin />
      </div>
      <div v-else-if="currentRepo" class="detail-content">
        <div class="detail-section">
          <div class="section-title">
            <icon-info-circle />
            基本信息
          </div>
          <a-descriptions :column="1" bordered>
            <a-descriptions-item label="仓库名称">
              {{ currentRepo.name }}
            </a-descriptions-item>
            <a-descriptions-item label="仓库地址">
              <a-link :href="currentRepo.url" target="_blank">
                {{ currentRepo.url }}
              </a-link>
            </a-descriptions-item>
            <a-descriptions-item label="默认分支">
              <a-tag color="arcoblue">{{ currentRepo.default_branch }}</a-tag>
            </a-descriptions-item>
            <a-descriptions-item label="描述">
              {{ currentRepo.description || '暂无描述' }}
            </a-descriptions-item>
            <a-descriptions-item label="状态">
              <a-tag :color="currentRepo.is_active ? 'green' : 'gray'">
                {{ currentRepo.is_active ? '活跃' : '休眠' }}
              </a-tag>
            </a-descriptions-item>
          </a-descriptions>
        </div>

        <div class="detail-section">
          <div class="section-title">
            <icon-sync />
            同步信息
          </div>
          <a-descriptions :column="1" bordered>
            <a-descriptions-item label="同步状态">
              <a-tag :color="getSyncStatusColor(currentRepo.sync_status)">
                {{ getSyncStatusText(currentRepo.sync_status) }}
              </a-tag>
            </a-descriptions-item>
            <a-descriptions-item label="本地路径" v-if="currentRepo.local_path">
              {{ currentRepo.local_path }}
            </a-descriptions-item>
            <a-descriptions-item label="最后同步">
              {{ currentRepo.last_sync_at ? formatTime(currentRepo.last_sync_at) : '从未同步' }}
            </a-descriptions-item>
            <a-descriptions-item label="最后分析">
              {{ currentRepo.last_analysis_at ? formatTime(currentRepo.last_analysis_at) : '从未分析' }}
            </a-descriptions-item>
            <a-descriptions-item label="同步错误" v-if="currentRepo.sync_error">
              <a-alert type="error" :content="currentRepo.sync_error" />
            </a-descriptions-item>
          </a-descriptions>
        </div>

        <div class="detail-section">
          <div class="section-title">
            <icon-clock-circle />
            时间信息
          </div>
          <a-descriptions :column="1" bordered>
            <a-descriptions-item label="创建时间">
              {{ formatTime(currentRepo.created_at) }}
            </a-descriptions-item>
            <a-descriptions-item label="更新时间">
              {{ formatTime(currentRepo.updated_at) }}
            </a-descriptions-item>
          </a-descriptions>
        </div>

        <div class="detail-actions">
          <a-space>
            <a-button type="primary" @click="handleSync(currentRepo)" :loading="syncing">
              <icon-sync />
              同步仓库
            </a-button>
            <a-button @click="handleViewBranches">
              <icon-branch />
              查看分支
            </a-button>
            <a-button @click="handleViewPRs">
              <icon-code-block />
              查看PR
            </a-button>
          </a-space>
        </div>
      </div>
    </a-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Message } from '@arco-design/web-vue'
import {
  IconRefresh,
  IconPlus,
  IconDelete,
  IconSync,
  IconEye,
  IconInfoCircle,
  IconClockCircle,
  IconBranch,
  IconCodeBlock
} from '@arco-design/web-vue/es/icon'
import dayjs from 'dayjs'
import {
  getRepositories,
  getRepository,
  createRepository,
  deleteRepository,
  syncRepository,
  type Repository,
  type RepositoryCreate,
} from '../api/repository'

const router = useRouter()
const loading = ref(false)
const showAddModal = ref(false)
const detailVisible = ref(false)
const detailLoading = ref(false)
const syncing = ref(false)

const repos = ref<Repository[]>([])
const currentRepo = ref<Repository | null>(null)

const pagination = reactive({
  current: 1,
  pageSize: 10,
  total: 0
})

const columns = [
  { title: '仓库名称', dataIndex: 'name', ellipsis: true },
  { title: '仓库地址', dataIndex: 'url', ellipsis: true },
  { title: '默认分支', dataIndex: 'default_branch' },
  { title: '同步状态', dataIndex: 'sync_status', slotName: 'syncStatus' },
  { title: '最后分析', dataIndex: 'last_analysis_at', slotName: 'lastAnalysis' },
  { title: '操作', slotName: 'operations', width: 220 }
]

const addForm = reactive<RepositoryCreate>({
  name: '',
  url: '',
  description: '',
  default_branch: 'main',
  is_active: true
})

const formatTime = (time: string) => {
  return dayjs(time).format('YYYY-MM-DD HH:mm')
}

const getSyncStatusColor = (status: string) => {
  const colors: Record<string, string> = {
    not_synced: 'gray',
    syncing: 'blue',
    synced: 'green',
    failed: 'red'
  }
  return colors[status] || 'gray'
}

const getSyncStatusText = (status: string) => {
  const texts: Record<string, string> = {
    not_synced: '未同步',
    syncing: '同步中',
    synced: '已同步',
    failed: '同步失败'
  }
  return texts[status] || status
}

const fetchRepos = async () => {
  loading.value = true
  try {
    repos.value = await getRepositories(true)
    pagination.total = repos.value.length
  } catch (error: any) {
    Message.error(error.message || '获取仓库列表失败')
  } finally {
    loading.value = false
  }
}

const handleRefresh = () => {
  fetchRepos()
}

const handlePageChange = (page: number) => {
  pagination.current = page
}

const handleSync = async (record: Repository) => {
  syncing.value = true
  try {
    const result = await syncRepository(record.id)
    Message.success(result.message || '同步任务已启动')
    fetchRepos()
    if (currentRepo.value && currentRepo.value.id === record.id) {
      currentRepo.value = await getRepository(record.id)
    }
  } catch (error: any) {
    Message.error(error.message || '同步失败')
  } finally {
    syncing.value = false
  }
}

const handleView = async (record: Repository) => {
  detailLoading.value = true
  detailVisible.value = true
  try {
    currentRepo.value = await getRepository(record.id)
  } catch (error: any) {
    Message.error(error.message || '获取仓库详情失败')
    detailVisible.value = false
  } finally {
    detailLoading.value = false
  }
}

const handleViewBranches = () => {
  if (currentRepo.value) {
    router.push({
      path: '/branches',
      query: { repoId: currentRepo.value.id }
    })
    detailVisible.value = false
  }
}

const handleViewPRs = () => {
  if (currentRepo.value) {
    router.push({
      path: '/prs',
      query: { repoId: currentRepo.value.id }
    })
    detailVisible.value = false
  }
}

const handleDelete = async (record: Repository) => {
  try {
    await deleteRepository(record.id)
    Message.success('删除成功')
    fetchRepos()
  } catch (error: any) {
    Message.error(error.message || '删除失败')
  }
}

const resetAddForm = () => {
  addForm.name = ''
  addForm.url = ''
  addForm.description = ''
  addForm.default_branch = 'main'
  addForm.is_active = true
}

const handleAdd = async () => {
  if (!addForm.name || !addForm.url) {
    Message.error('请填写必填项')
    return
  }
  try {
    await createRepository(addForm)
    Message.success('添加成功')
    showAddModal.value = false
    resetAddForm()
    fetchRepos()
  } catch (error: any) {
    Message.error(error.message || '添加失败')
  }
}

onMounted(() => {
  fetchRepos()
})
</script>

<style scoped>
.repos {
  padding: 0;
}

.repos :deep(.arco-table) {
  border-radius: 4px;
}

.repos :deep(.arco-table-th) {
  font-weight: 600;
  background-color: var(--color-fill-1);
}

.repos :deep(.arco-table-td) {
  padding: 16px;
  vertical-align: middle;
}

.repos :deep(.arco-table-tr:hover .arco-table-td) {
  background-color: var(--color-fill-1);
}

.detail-loading {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 400px;
}

.detail-content {
  padding: 0;
}

.detail-section {
  margin-bottom: 24px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text-1);
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--color-border-2);
}

.section-title :deep(.arco-icon) {
  font-size: 18px;
  color: rgb(var(--primary-6));
}

.detail-actions {
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid var(--color-border-2);
}
</style>
