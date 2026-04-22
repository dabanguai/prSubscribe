<template>
  <div class="login-container">
    <div class="login-box">
      <div class="login-header">
        <img src="@/assets/logo.svg" alt="logo" class="logo" />
        <h1>Code Analysis Platform</h1>
        <p>代码变更分析平台</p>
      </div>
      <a-form
        :model="form"
        :rules="rules"
        @submit="handleLogin"
      >
        <a-form-item field="apiKey" :validate-trigger="['change', 'blur']">
          <a-input
            v-model="form.apiKey"
            placeholder="请输入 API Key"
            size="large"
          >
            <template #prefix>
              <icon-lock />
            </template>
          </a-input>
        </a-form-item>
        <a-form-item>
          <a-button
            type="primary"
            html-type="submit"
            long
            size="large"
            :loading="loading"
          >
            登录
          </a-button>
        </a-form-item>
      </a-form>
      <div class="login-footer">
        <p>请输入后端配置的 API Key 进行认证</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { Message } from '@arco-design/web-vue'
import { IconLock } from '@arco-design/web-vue/es/icon'
import axios from 'axios'

const router = useRouter()
const loading = ref(false)

const form = reactive({
  apiKey: ''
})

const rules = {
  apiKey: [
    { required: true, message: '请输入 API Key' }
  ]
}

const handleLogin = async () => {
  if (!form.apiKey) {
    Message.error('请输入 API Key')
    return
  }

  loading.value = true
  try {
    await axios.get('/api/health')
    localStorage.setItem('apiKey', form.apiKey)
    localStorage.setItem('isLoggedIn', 'true')
    Message.success('登录成功')
    router.push('/dashboard')
  } catch (error) {
    Message.error('认证失败，请检查 API Key 是否正确')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.login-box {
  width: 400px;
  padding: 40px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
}

.login-header {
  text-align: center;
  margin-bottom: 32px;
}

.logo {
  width: 64px;
  height: 64px;
  margin-bottom: 16px;
}

.login-header h1 {
  font-size: 24px;
  font-weight: 600;
  color: #1d2129;
  margin: 0 0 8px 0;
}

.login-header p {
  font-size: 14px;
  color: #86909c;
  margin: 0;
}

.login-footer {
  margin-top: 24px;
  text-align: center;
}

.login-footer p {
  font-size: 12px;
  color: #86909c;
  margin: 0;
}
</style>
