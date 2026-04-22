<template>
  <div class="config">
    <a-card title="系统配置">
      <a-form
        :model="form"
        :label-col="{ span: 6 }"
        :wrapper-col="{ span: 14 }"
        layout="horizontal"
      >
        <a-divider content-position="left">应用配置</a-divider>
        <a-form-item label="应用名称">
          <a-input v-model="form.appName" placeholder="请输入应用名称" />
        </a-form-item>
        <a-form-item label="调试模式">
          <a-switch v-model="form.debug" />
        </a-form-item>

        <a-divider content-position="left">API 认证</a-divider>
        <a-form-item label="API Key">
          <a-input-password v-model="form.apiKey" placeholder="请输入 API Key" />
          <template #help>
            <span class="form-help">用于客户端认证的 API Key</span>
          </template>
        </a-form-item>

        <a-divider content-position="left">飞书配置</a-divider>
        <a-form-item label="App ID">
          <a-input v-model="form.feishuAppId" placeholder="请输入飞书 App ID" />
        </a-form-item>
        <a-form-item label="App Secret">
          <a-input-password v-model="form.feishuAppSecret" placeholder="请输入飞书 App Secret" />
        </a-form-item>
        <a-form-item label="Webhook URL">
          <a-input v-model="form.feishuWebhookUrl" placeholder="请输入飞书 Webhook URL" />
        </a-form-item>
        <a-form-item label="飞书域名">
          <a-input v-model="form.feishuDomain" placeholder="my.feishu.cn" />
          <template #help>
            <span class="form-help">飞书文档域名，默认为 my.feishu.cn，企业版可能为 xxx.feishu.cn</span>
          </template>
        </a-form-item>
        <a-form-item label="知识库父文档 Token">
          <a-input v-model="form.feishuWikiParentToken" placeholder="FDZEwEAsKiu5AxkLq2Oc6PbFn8e" />
          <template #help>
            <span class="form-help">生成的文档将作为此文档的子文档。从飞书文档 URL 中获取，如 https://my.feishu.cn/wiki/FDZEwEAsKiu5AxkLq2Oc6PbFn8e 中的 FDZEwEAsKiu5AxkLq2Oc6PbFn8e</span>
          </template>
        </a-form-item>
        <a-form-item label="启用长轮询">
          <a-switch v-model="form.feishuLongpollEnabled" />
        </a-form-item>

        <a-divider content-position="left">飞书 MCP 配置</a-divider>
        <a-form-item label="启用 MCP">
          <a-switch v-model="form.feishuMcpEnabled" />
          <template #help>
            <span class="form-help">启用飞书 MCP 服务，用于创建飞书文档等操作</span>
          </template>
        </a-form-item>
        <a-form-item label="MCP Base URL">
          <a-input v-model="form.feishuMcpBaseUrl" placeholder="https://mcp.feishu.cn/mcp" />
          <template #help>
            <span class="form-help">飞书 MCP 服务地址，默认为官方地址</span>
          </template>
        </a-form-item>
        <a-form-item label="MCP TAT">
          <a-input-password v-model="form.feishuMcpTat" placeholder="请输入飞书 MCP TAT (可选)" />
          <template #help>
            <span class="form-help">飞书 MCP 租户访问令牌。如果不填，将使用 App ID 和 App Secret 自动获取</span>
          </template>
        </a-form-item>

        <a-divider content-position="left">LLM 配置</a-divider>
        <a-form-item label="API Base URL">
          <a-input v-model="form.openaiBaseUrl" placeholder="请输入 API Base URL" />
        </a-form-item>
        <a-form-item label="API Key">
          <a-input-password v-model="form.openaiApiKey" placeholder="请输入 LLM API Key" />
        </a-form-item>
        <a-form-item label="模型">
          <a-select v-model="form.openaiModel" placeholder="请选择模型" allow-create>
            <a-option v-for="model in availableModels" :key="model" :value="model">
              {{ model }}
            </a-option>
          </a-select>
        </a-form-item>
        <a-form-item label="可用模型管理">
          <div class="model-manager">
            <div class="model-list">
              <div v-for="(model, index) in editableModels" :key="index" class="model-item">
                <a-input
                  v-model="editableModels[index]"
                  placeholder="模型名称"
                  size="small"
                  :style="{ width: '200px' }"
                />
                <a-button
                  type="text"
                  status="danger"
                  size="small"
                  @click="removeModel(index)"
                  :disabled="editableModels.length <= 1"
                >
                  <template #icon><icon-delete /></template>
                </a-button>
              </div>
            </div>
            <a-button type="dashed" size="small" @click="addModel" :style="{ marginTop: '8px' }">
              <template #icon><icon-plus /></template>
              添加模型
            </a-button>
          </div>
          <template #help>
            <span class="form-help">增删可用模型列表，保存配置后生效。当前选中的模型：{{ form.openaiModel }}</span>
          </template>
        </a-form-item>
        <a-form-item label="Temperature">
          <a-slider v-model="form.openaiTemperature" :min="0" :max="1" :step="0.1" />
        </a-form-item>
        <a-form-item label="Max Tokens">
          <a-input-number v-model="form.openaiMaxTokens" :min="100" :max="10000" :step="100" />
        </a-form-item>

        <a-divider content-position="left">Git 配置</a-divider>
        <a-form-item label="仓库路径">
          <a-input v-model="form.gitRepoPath" placeholder="请输入仓库路径" />
        </a-form-item>
        <a-form-item label="默认分支">
          <a-input v-model="form.gitDefaultBranch" placeholder="请输入默认分支" />
        </a-form-item>
        <a-form-item label="最大文件数">
          <a-input-number v-model="form.gitMaxFiles" :min="1" :max="100" />
        </a-form-item>

        <a-divider content-position="left">Gitee 配置</a-divider>
        <a-form-item label="Gitee Token">
          <a-input-password v-model="form.giteeToken" placeholder="请输入 Gitee API Token" />
          <template #help>
            <span class="form-help">用于访问 Gitee API，需要 projects 权限。在 Gitee 设置 → 私人令牌 中生成</span>
          </template>
        </a-form-item>
        
        <a-divider content-position="left">定时任务</a-divider>
        <a-form-item label="启用定时任务">
          <a-switch v-model="form.scheduleEnabled" />
        </a-form-item>
        <a-form-item label="Cron 表达式">
          <a-input v-model="form.scheduleCron" placeholder="0 9 * * *" />
          <template #help>
            <span class="form-help">格式: 分 时 日 月 周 (如: 0 9 * * * 表示每天 9 点)</span>
          </template>
        </a-form-item>

        <a-divider content-position="left">数据库配置</a-divider>
        <a-form-item label="数据库 URL">
          <a-input v-model="form.databaseUrl" placeholder="mysql+pymysql://user:pass@host:port/db" />
        </a-form-item>

        <a-form-item :wrapper-col="{ offset: 6, span: 14 }">
          <a-space>
            <a-button type="primary" :loading="saving" @click="handleSave">
              保存配置
            </a-button>
            <a-button @click="handleReset">
              重置
            </a-button>
          </a-space>
        </a-form-item>
      </a-form>
    </a-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { Message } from '@arco-design/web-vue'
import { IconDelete, IconPlus } from '@arco-design/web-vue/es/icon'

const saving = ref(false)
const loading = ref(true)

const availableModels = ref<string[]>(['qwen-plus', 'qwen-turbo', 'gpt-4', 'gpt-3.5-turbo', 'glm-5'])
const editableModels = ref<string[]>([...availableModels.value])

const form = reactive({
  appName: 'code-analysis-agent',
  debug: false,
  apiKey: '',
  feishuAppId: '',
  feishuAppSecret: '',
  feishuWebhookUrl: '',
  feishuDomain: 'my.feishu.cn',
  feishuWikiParentToken: '',
  feishuMcpEnabled: false,
  feishuMcpBaseUrl: 'https://mcp.feishu.cn/mcp',
  feishuMcpTat: '',
  feishuLongpollEnabled: true,
  openaiApiKey: '',
  openaiModel: 'qwen-plus',
  openaiBaseUrl: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
  openaiTemperature: 0.7,
  openaiMaxTokens: 2000,
  gitRepoPath: './repo',
  gitDefaultBranch: 'main',
  gitMaxFiles: 50,
  giteeToken: '',
  scheduleEnabled: true,
  scheduleCron: '0 9 * * *',
  databaseUrl: 'mysql+pymysql://root:123123@localhost:3306/code_analysis'
})

// 从API获取配置
const fetchConfig = async () => {
  loading.value = true
  try {
    const response = await fetch('/api/v1/config/feishu_config')
    if (response.ok) {
      const configData = await response.json()
      const config = configData.config
      // 映射 snake_case 到 camelCase
      form.appName = config.app_name ?? form.appName
      form.debug = config.debug ?? form.debug
      form.apiKey = config.api_key ?? form.apiKey
      form.feishuAppId = config.feishu_app_id ?? form.feishuAppId
      form.feishuAppSecret = config.feishu_app_secret ?? form.feishuAppSecret
      form.feishuWebhookUrl = config.feishu_webhook_url ?? form.feishuWebhookUrl
      form.feishuDomain = config.feishu_domain ?? form.feishuDomain
      form.feishuWikiParentToken = config.feishu_wiki_parent_token ?? form.feishuWikiParentToken
      form.feishuMcpEnabled = config.feishu_mcp_enabled ?? form.feishuMcpEnabled
      form.feishuMcpBaseUrl = config.feishu_mcp_base_url ?? form.feishuMcpBaseUrl
      form.feishuMcpTat = config.feishu_mcp_tat ?? form.feishuMcpTat
      form.feishuLongpollEnabled = config.feishu_longpoll_enabled ?? form.feishuLongpollEnabled
      form.openaiApiKey = config.openai_api_key ?? form.openaiApiKey
      form.openaiModel = config.openai_model ?? form.openaiModel
      form.openaiBaseUrl = config.openai_base_url ?? form.openaiBaseUrl
      form.openaiTemperature = config.openai_temperature ?? form.openaiTemperature
      form.openaiMaxTokens = config.openai_max_tokens ?? form.openaiMaxTokens
      form.gitRepoPath = config.git_repo_path ?? form.gitRepoPath
      form.gitDefaultBranch = config.git_default_branch ?? form.gitDefaultBranch
      form.gitMaxFiles = config.git_max_files ?? form.gitMaxFiles
      form.giteeToken = config.gitee_token ?? form.giteeToken
      form.scheduleEnabled = config.schedule_enabled ?? form.scheduleEnabled
      form.scheduleCron = config.schedule_cron ?? form.scheduleCron
      form.databaseUrl = config.database_url ?? form.databaseUrl

      if (config.openai_available_models) {
        const models = typeof config.openai_available_models === 'string'
          ? JSON.parse(config.openai_available_models)
          : config.openai_available_models
        if (Array.isArray(models)) {
          availableModels.value = models
          editableModels.value = [...models]
        }
      }
      
      if (config.api_key) {
        localStorage.setItem('apiKey', config.api_key)
      }
    }
  } catch (error) {
    console.error('获取配置失败:', error)
  } finally {
    loading.value = false
  }
}

// 保存配置到API
const handleSave = async () => {
  saving.value = true
  try {
    // 准备配置数据
    const configData = {
      name: 'feishu_config',
      config: {
        app_name: form.appName,
        debug: form.debug,
        api_key: form.apiKey,
        feishu_app_id: form.feishuAppId,
        feishu_app_secret: form.feishuAppSecret,
        feishu_webhook_url: form.feishuWebhookUrl,
        feishu_domain: form.feishuDomain,
        feishu_wiki_parent_token: form.feishuWikiParentToken,
        feishu_mcp_enabled: form.feishuMcpEnabled,
        feishu_mcp_base_url: form.feishuMcpBaseUrl,
        feishu_mcp_tat: form.feishuMcpTat,
        feishu_longpoll_enabled: form.feishuLongpollEnabled,
        openai_api_key: form.openaiApiKey,
        openai_model: form.openaiModel,
        openai_available_models: editableModels.value.filter(m => m.trim() !== ''),
        openai_base_url: form.openaiBaseUrl,
        openai_temperature: form.openaiTemperature,
        openai_max_tokens: form.openaiMaxTokens,
        git_repo_path: form.gitRepoPath,
        git_default_branch: form.gitDefaultBranch,
        git_max_files: form.gitMaxFiles,
        gitee_token: form.giteeToken,
        schedule_enabled: form.scheduleEnabled,
        schedule_cron: form.scheduleCron,
        database_url: form.databaseUrl
      }
    }

    // 调用API保存配置
    const response = await fetch('/api/v1/config/feishu_config', {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        config: configData.config,
        updated_at: new Date().toISOString()
      })
    })

    if (response.ok) {
      if (form.apiKey) {
        localStorage.setItem('apiKey', form.apiKey)
      }
      availableModels.value = editableModels.value.filter(m => m.trim() !== '')
      Message.success('配置保存成功')
    } else {
      // 如果配置不存在，尝试创建
      const createResponse = await fetch('/api/v1/config', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(configData)
      })

      if (createResponse.ok) {
        Message.success('配置保存成功')
      } else {
        throw new Error('保存配置失败')
      }
    }
  } catch (error) {
    console.error('保存配置失败:', error)
    Message.error('配置保存失败')
  } finally {
    saving.value = false
  }
}

const handleReset = () => {
  Object.assign(form, {
    appName: 'code-analysis-agent',
    debug: false,
    apiKey: '',
    feishuAppId: '',
    feishuAppSecret: '',
    feishuWebhookUrl: '',
    feishuDomain: 'my.feishu.cn',
    feishuWikiParentToken: '',
    feishuMcpEnabled: false,
    feishuMcpBaseUrl: 'https://mcp.feishu.cn/mcp',
    feishuMcpTat: '',
    feishuLongpollEnabled: true,
    openaiApiKey: '',
    openaiModel: 'qwen-plus',
    openaiBaseUrl: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
    openaiTemperature: 0.7,
    openaiMaxTokens: 2000,
    gitRepoPath: './repo',
    gitDefaultBranch: 'main',
    gitMaxFiles: 50,
    giteeToken: '',
    scheduleEnabled: true,
    scheduleCron: '0 9 * * *',
    databaseUrl: 'mysql+pymysql://root:123123@localhost:3306/code_analysis'
  })
  const defaultModels = ['qwen-plus', 'qwen-turbo', 'gpt-4', 'gpt-3.5-turbo', 'glm-5']
  availableModels.value = [...defaultModels]
  editableModels.value = [...defaultModels]
  Message.info('配置已重置')
}

const addModel = () => {
  editableModels.value.push('')
}

const removeModel = (index: number) => {
  if (editableModels.value.length <= 1) return
  const removed = editableModels.value.splice(index, 1)[0]
  if (removed === form.openaiModel) {
    form.openaiModel = editableModels.value[0] || ''
  }
}

// 页面加载时获取配置
onMounted(() => {
  fetchConfig()
})
</script>

<style scoped>
.config {
  padding: 0;
}

.form-help {
  font-size: 12px;
  color: #86909c;
}

.model-manager {
  width: 100%;
}

.model-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.model-item {
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>
