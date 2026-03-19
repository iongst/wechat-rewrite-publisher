<template>
  <el-container class="layout">
    <el-aside width="180px" class="sidebar">
      <div class="logo">公众号助手</div>
      <el-menu :default-active="'/settings'" router>
        <el-menu-item index="/articles">
          <el-icon><Document /></el-icon>文章列表
        </el-menu-item>
        <el-menu-item index="/history">
          <el-icon><Clock /></el-icon>发布历史
        </el-menu-item>
        <el-menu-item index="/settings">
          <el-icon><Setting /></el-icon>系统设置
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-main>
      <el-card style="max-width:600px;margin-top:20px" v-loading="loading">
        <template #header>LLM 接口配置</template>

        <el-form :model="form" label-width="110px" label-position="left">
          <el-form-item label="API Key">
            <el-input
              v-model="form.OPENAI_API_KEY"
              type="password"
              show-password
              :placeholder="maskedKey || '请输入 API Key'"
              clearable
            />
          </el-form-item>

          <el-form-item label="Base URL">
            <el-select
              v-model="presetUrl"
              placeholder="选择预设或自定义"
              style="width:200px;margin-right:8px"
              @change="onPresetChange"
            >
              <el-option label="OpenAI 官方" value="https://api.openai.com/v1" />
              <el-option label="通义千问（阿里云）" value="https://dashscope.aliyuncs.com/compatible-mode/v1" />
              <el-option label="DeepSeek" value="https://api.deepseek.com/v1" />
              <el-option label="自定义" value="custom" />
            </el-select>
            <el-input
              v-if="presetUrl === 'custom'"
              v-model="form.OPENAI_BASE_URL"
              placeholder="https://your-api-endpoint/v1"
              style="margin-top:8px"
            />
          </el-form-item>

          <el-form-item label="模型名称">
            <el-input v-model="form.OPENAI_MODEL" placeholder="如 gpt-4o、qwen-vl-plus" />
            <div style="font-size:12px;color:#909399;margin-top:4px">
              图片识别功能需要支持视觉输入的模型（如 gpt-4o、qwen-vl-plus）
            </div>
          </el-form-item>

          <el-form-item label="改写模型">
            <el-input v-model="form.OPENAI_REWRITE_MODEL" placeholder="留空则使用上方模型名称" />
            <div style="font-size:12px;color:#909399;margin-top:4px">
              可指定专门用于文章改写的模型（如 qwen-plus），留空则沿用模型名称
            </div>
          </el-form-item>

          <el-form-item>
            <el-button type="primary" :loading="saving" @click="handleSave">保存设置</el-button>
            <el-button @click="handleTest" :loading="testing" style="margin-left:8px">测试连接</el-button>
          </el-form-item>
        </el-form>

        <el-alert
          v-if="testResult"
          :title="testResult.message"
          :type="testResult.ok ? 'success' : 'error'"
          style="margin-top:12px"
          show-icon
        />
      </el-card>
    </el-main>
  </el-container>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { settingsApi } from '../api/settings'

const loading = ref(false)
const saving = ref(false)
const testing = ref(false)
const maskedKey = ref('')
const presetUrl = ref('https://api.openai.com/v1')
const testResult = ref(null)

const KNOWN_URLS = [
  'https://api.openai.com/v1',
  'https://dashscope.aliyuncs.com/compatible-mode/v1',
  'https://api.deepseek.com/v1',
]

const form = reactive({
  OPENAI_API_KEY: '',
  OPENAI_BASE_URL: 'https://api.openai.com/v1',
  OPENAI_MODEL: 'gpt-4o-mini',
  OPENAI_REWRITE_MODEL: '',
})

function onPresetChange(val) {
  if (val !== 'custom') {
    form.OPENAI_BASE_URL = val
  }
}

async function load() {
  loading.value = true
  try {
    const data = await settingsApi.get()
    maskedKey.value = data.OPENAI_API_KEY_MASKED || ''
    form.OPENAI_BASE_URL = data.OPENAI_BASE_URL || 'https://api.openai.com/v1'
    form.OPENAI_MODEL = data.OPENAI_MODEL || 'gpt-4o-mini'
    form.OPENAI_REWRITE_MODEL = data.OPENAI_REWRITE_MODEL || ''

    presetUrl.value = KNOWN_URLS.includes(form.OPENAI_BASE_URL)
      ? form.OPENAI_BASE_URL
      : 'custom'
  } finally {
    loading.value = false
  }
}

async function handleSave() {
  saving.value = true
  testResult.value = null
  try {
    const payload = {
      OPENAI_BASE_URL: form.OPENAI_BASE_URL,
      OPENAI_MODEL: form.OPENAI_MODEL,
      OPENAI_REWRITE_MODEL: form.OPENAI_REWRITE_MODEL || null,
    }
    if (form.OPENAI_API_KEY) {
      payload.OPENAI_API_KEY = form.OPENAI_API_KEY
    }
    await settingsApi.update(payload)
    ElMessage.success('设置已保存')
    form.OPENAI_API_KEY = ''
    await load()
  } finally {
    saving.value = false
  }
}

async function handleTest() {
  testing.value = true
  testResult.value = null
  try {
    // Simple test: call /health to verify backend is up, then
    // send a minimal completion request
    const { default: http } = await import('../api/index')
    await http.post('/settings/test')
    testResult.value = { ok: true, message: '连接成功！模型可正常调用。' }
  } catch (e) {
    testResult.value = {
      ok: false,
      message: e.response?.data?.detail || '连接失败，请检查 API Key 和 Base URL',
    }
  } finally {
    testing.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.layout { height: 100vh; }
.sidebar { background: #304156; }
.logo { color: #fff; font-size: 15px; font-weight: bold; padding: 18px 12px; text-align: center; }
</style>
