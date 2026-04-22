const API_BASE = '/api/v1'

export interface Repository {
  id: string
  name: string
  url: string
  description?: string
  default_branch: string
  local_path?: string
  sync_status: string
  last_sync_at?: string
  last_analysis_at?: string
  sync_error?: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface RepositoryCreate {
  name: string
  url: string
  description?: string
  default_branch?: string
  is_active?: boolean
}

export interface RepositoryUpdate {
  name?: string
  url?: string
  description?: string
  default_branch?: string
  is_active?: boolean
}

/**
 * 获取仓库列表
 * @param isActive 是否启用
 */
export async function getRepositories(isActive?: boolean): Promise<Repository[]> {
  const params = new URLSearchParams()
  if (isActive !== undefined) {
    params.append('is_active', String(isActive))
  }
  const url = `${API_BASE}/repositories${params.toString() ? '?' + params.toString() : ''}`
  const response = await fetch(url)
  if (!response.ok) {
    throw new Error(`获取仓库列表失败: ${response.statusText}`)
  }
  return response.json()
}

export interface PullRequest {
  number: number
  title: string
  body: string
  state: string
  user: {
    login: string
    name: string
    avatar_url: string
  }
  created_at: string
  updated_at: string
  merged_at: string
  head: {
    ref: string
    sha: string
  }
  base: {
    ref: string
    sha: string
  }
  html_url: string
  mergeable: boolean
  merged: boolean
}

/**
 * 获取仓库PR列表
 * @param repoId 仓库ID
 * @param state PR状态 (open, closed, all)
 * @param page 页码
 * @param perPage 每页数量
 */
export async function getRepositoryPulls(
  repoId: string,
  state: string = 'open',
  page: number = 1,
  perPage: number = 20
): Promise<{ data: PullRequest[]; page: number; per_page: number; total: number }> {
  const params = new URLSearchParams()
  params.append('state', state)
  params.append('page', String(page))
  params.append('per_page', String(perPage))
  const response = await fetch(`${API_BASE}/repositories/${repoId}/pulls?${params.toString()}`)
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}))
    throw new Error(errorData.detail || `获取PR列表失败: ${response.statusText}`)
  }
  return response.json()
}

/**
 * 获取单个PR详情
 * @param repoId 仓库ID
 * @param prNumber PR编号
 */
export async function getRepositoryPull(repoId: string, prNumber: number): Promise<PullRequest> {
  const response = await fetch(`${API_BASE}/repositories/${repoId}/pulls/get`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ pr_number: prNumber }),
  })
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}))
    throw new Error(errorData.detail || `获取PR详情失败: ${response.statusText}`)
  }
  return response.json()
}

/**
 * 分析单个提交
 * @param repoId 仓库ID
 * @param commitHash 提交哈希
 */
export async function analyzeRepositoryCommit(
  repoId: string,
  commitHash: string
): Promise<{ success: boolean; data: { id: string; commit_hash: string; summary: string; document_url: string; status: string } }> {
  const response = await fetch(`${API_BASE}/repositories/${repoId}/analyze-commit`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ commit_hash: commitHash }),
  })
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}))
    throw new Error(errorData.detail || `分析提交失败: ${response.statusText}`)
  }
  return response.json()
}

/**
 * 分析PR
 * @param repoId 仓库ID
 * @param prNumber PR编号
 */
export async function analyzeRepositoryPR(
  repoId: string,
  prNumber: number
): Promise<{ success: boolean; data: { id: string; pr_number: number; summary: string; document_url: string; status: string } }> {
  const response = await fetch(`${API_BASE}/repositories/${repoId}/analyze-pr`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ pr_number: prNumber }),
  })
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}))
    throw new Error(errorData.detail || `分析PR失败: ${response.statusText}`)
  }
  return response.json()
}

/**
 * 获取仓库详情
 * @param repoId 仓库ID
 */
export async function getRepository(repoId: string): Promise<Repository> {
  const response = await fetch(`${API_BASE}/repositories/${repoId}`)
  if (!response.ok) {
    throw new Error(`获取仓库详情失败: ${response.statusText}`)
  }
  return response.json()
}

/**
 * 创建仓库
 * @param data 仓库数据
 */
export async function createRepository(data: RepositoryCreate): Promise<Repository> {
  const response = await fetch(`${API_BASE}/repositories`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}))
    throw new Error(errorData.detail || `创建仓库失败: ${response.statusText}`)
  }
  return response.json()
}

/**
 * 更新仓库
 * @param repoId 仓库ID
 * @param data 仓库数据
 */
export async function updateRepository(repoId: string, data: RepositoryUpdate): Promise<Repository> {
  const response = await fetch(`${API_BASE}/repositories/${repoId}`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}))
    throw new Error(errorData.detail || `更新仓库失败: ${response.statusText}`)
  }
  return response.json()
}

/**
 * 删除仓库
 * @param repoId 仓库ID
 */
export async function deleteRepository(repoId: string): Promise<void> {
  const response = await fetch(`${API_BASE}/repositories/${repoId}`, {
    method: 'DELETE',
  })
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}))
    throw new Error(errorData.detail || `删除仓库失败: ${response.statusText}`)
  }
}

/**
 * 同步仓库
 * @param repoId 仓库ID
 */
export async function syncRepository(repoId: string): Promise<{ id: string; sync_status: string; message: string }> {
  const response = await fetch(`${API_BASE}/repositories/${repoId}/sync`, {
    method: 'POST',
  })
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}))
    throw new Error(errorData.detail || `同步仓库失败: ${response.statusText}`)
  }
  return response.json()
}

/**
 * 获取仓库分析记录
 * @param repoId 仓库ID
 * @param page 页码
 * @param pageSize 每页数量
 */
export async function getRepositoryAnalyses(
  repoId: string,
  page: number = 1,
  pageSize: number = 20
): Promise<{ data: any[]; total: number; page: number; page_size: number }> {
  const params = new URLSearchParams()
  params.append('page', String(page))
  params.append('page_size', String(pageSize))
  const response = await fetch(`${API_BASE}/repositories/${repoId}/analyses?${params.toString()}`)
  if (!response.ok) {
    throw new Error(`获取仓库分析记录失败: ${response.statusText}`)
  }
  return response.json()
}


export interface Branch {
  name: string
  commit_sha: string
  commit_message: string
  commit_author: string
  commit_date: string
  is_protected: boolean
  is_default?: boolean
}

/**
 * 获取仓库分支列表
 * @param repoId 仓库ID
 */
export async function getRepositoryBranches(repoId: string): Promise<{ data: Branch[]; total: number }> {
  const response = await fetch(`${API_BASE}/repositories/${repoId}/branches`)
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}))
    throw new Error(errorData.detail || `获取分支列表失败: ${response.statusText}`)
  }
  return response.json()
}

/**
 * 获取仓库详细信息
 * @param repoId 仓库ID
 */
export async function getRepositoryInfo(repoId: string): Promise<{
  name: string
  full_name: string
  description: string
  default_branch: string
  stars: number
  forks: number
  open_issues: number
  html_url: string
}> {
  const response = await fetch(`${API_BASE}/repositories/${repoId}/info`)
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}))
    throw new Error(errorData.detail || `获取仓库信息失败: ${response.statusText}`)
  }
  return response.json()
}

export interface Commit {
  sha: string
  message: string
  author: string
  author_email: string
  date: string
  html_url: string
}

/**
 * 获取仓库提交历史
 * @param repoId 仓库ID
 * @param branch 分支名称
 * @param page 页码
 * @param perPage 每页数量
 */
export async function getRepositoryCommits(
  repoId: string,
  branch?: string,
  page: number = 1,
  perPage: number = 20
): Promise<{ data: Commit[]; page: number; per_page: number; total: number }> {
  const params = new URLSearchParams()
  params.append('page', String(page))
  params.append('per_page', String(perPage))
  if (branch) {
    params.append('branch', branch)
  }
  const response = await fetch(`${API_BASE}/repositories/${repoId}/commits?${params.toString()}`)
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}))
    throw new Error(errorData.detail || `获取提交历史失败: ${response.statusText}`)
  }
  return response.json()
}

/**
 * 触发仓库分支分析
 * @param repoId 仓库ID
 * @param branch 分支名称
 * @param since 时间范围
 */
export async function analyzeRepositoryBranch(
  repoId: string,
  branch: string,
  since: string = '24 hours ago'
): Promise<{ success: boolean; data: { id: string; summary: string; document_url: string; status: string } }> {
  const params = new URLSearchParams()
  params.append('branch', branch)
  params.append('since', since)
  const response = await fetch(`${API_BASE}/repositories/${repoId}/analyze?${params.toString()}`, {
    method: 'POST',
  })
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}))
    throw new Error(errorData.detail || `触发分析失败: ${response.statusText}`)
  }
  return response.json()
}