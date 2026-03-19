<template>
  <el-container class="layout">
    <el-aside width="180px" class="sidebar">
      <div class="logo">公众号助手</div>
      <el-menu :default-active="'/articles'" router>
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

    <el-main class="main-area" v-loading="loading">
      <!-- 等待/改写进行中 -->
      <div v-if="isPending" class="status-center">
        <el-icon class="spinning" size="40"><Loading /></el-icon>
        <p>{{ rewrite?.status === 'pending' ? '任务等待中…' : '正在改写中，请稍候…' }}</p>
      </div>

      <!-- 改写失败 -->
      <div v-else-if="rewrite?.status === 'failed'" class="status-center">
        <el-icon size="40" color="#f56c6c"><CircleClose /></el-icon>
        <p>改写失败：{{ rewrite.error_msg }}</p>
        <el-button @click="$router.back()">返回</el-button>
      </div>

      <!-- 改写完成 -->
      <template v-else-if="rewrite?.status === 'done'">
        <!-- 缺失图片提示 -->
        <el-alert
          v-if="missingPlaceholders.length"
          type="warning"
          :closable="false"
          style="margin-bottom:12px"
        >
          <template #title>
            以下图片占位符在改写结果中未找到（{{ missingPlaceholders.join(', ') }}），对应图片将不会出现在预览中。
          </template>
        </el-alert>

        <div class="editor-layout">
          <!-- 左侧：Markdown 编辑 -->
          <div class="pane pane-left">
            <div class="pane-header">
              <span>Markdown 源码</span>
              <div>
                <el-button size="small" :loading="saving" @click="handleSave">保存修改</el-button>
                <el-button size="small" type="warning" @click="showRewriteDialog = true" style="margin-left:6px">重新改写</el-button>
              </div>
            </div>
            <div class="title-row">
              <el-input v-model="editTitle" placeholder="改写标题" />
            </div>
            <textarea
              v-model="editContent"
              class="md-editor"
              spellcheck="false"
              @input="debouncedPreview"
            />
          </div>

          <!-- 右侧：预览 + 发布 -->
          <div class="pane pane-right">
            <div class="pane-header">
              <div style="display:flex;align-items:center;gap:8px">
                <span>预览</span>
                <el-select v-model="currentTheme" size="small" style="width:110px">
                  <el-option
                    v-for="t in THEME_OPTIONS"
                    :key="t.value"
                    :label="t.label"
                    :value="t.value"
                  />
                </el-select>
              </div>
              <div>
                <el-button size="small" @click="copyHtml">复制 HTML</el-button>
                <el-button size="small" type="primary" @click="showPublishPanel = !showPublishPanel" style="margin-left:6px">发布</el-button>
              </div>
            </div>

            <!-- 发布面板 -->
            <div v-if="showPublishPanel" class="publish-panel">
              <el-select v-model="selectedPlatforms" multiple placeholder="选择发布平台" style="width:100%;margin-bottom:8px">
                <el-option
                  v-for="p in platforms"
                  :key="p.id"
                  :label="p.name"
                  :value="p.id"
                />
              </el-select>
              <el-button type="primary" :loading="publishing" @click="handlePublish" style="width:100%">确认发布</el-button>
            </div>

            <div class="preview-scroll">
              <div class="preview-card">
                <div class="preview-title">{{ editTitle }}</div>
                <div class="wechat-preview" v-html="previewHtml" />
              </div>
            </div>
          </div>
        </div>
      </template>
    </el-main>
  </el-container>

  <!-- 重新改写对话框 -->
  <el-dialog v-model="showRewriteDialog" title="重新改写" width="460px">
    <el-form :model="rewriteForm" label-width="80px">
      <el-form-item label="前置说明">
        <el-input
          v-model="rewriteForm.context_description"
          type="textarea"
          :rows="4"
          placeholder="描述文章核心主题或背景，例如：本文面向6-12岁儿童家长，介绍科学陪伴阅读的方法"
        />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="showRewriteDialog = false">取消</el-button>
      <el-button type="primary" :loading="rewriting" @click="handleRewrite">开始改写</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { rewriteApi } from '../api/rewrite'
import { publishApi } from '../api/publish'
import { renderWechatMarkdown, THEME_OPTIONS } from '../utils/wechatRenderer'

const route = useRoute()
const router = useRouter()

const articleId = Number(route.params.id)
const rewriteId = Number(route.params.rewriteId)

const loading = ref(false)
const saving = ref(false)
const publishing = ref(false)
const rewriting = ref(false)
const showPublishPanel = ref(false)
const showRewriteDialog = ref(false)
const currentTheme = ref('wechat')

const rewrite = ref(null)
const editTitle = ref('')
const editContent = ref('')
const platforms = ref([])
const selectedPlatforms = ref([])

const rewriteForm = ref({
  context_description: '',
})

let pollTimer = null

const isPending = computed(() =>
  rewrite.value?.status === 'pending' || rewrite.value?.status === 'rewriting'
)
const imageMapping = computed(() => rewrite.value?.meta_data?.image_mapping || {})
const missingPlaceholders = computed(() => rewrite.value?.meta_data?.missing_placeholders || [])

const previewHtml = computed(() =>
  editContent.value
    ? renderWechatMarkdown(editContent.value, imageMapping.value, currentTheme.value)
    : ''
)

function debouncedPreview() {}

async function load() {
  loading.value = true
  try {
    const data = await rewriteApi.get(rewriteId)
    rewrite.value = data
    if (data.status === 'done') {
      editTitle.value = data.title || ''
      editContent.value = data.content || ''
      stopPolling()
    } else if (data.status === 'rewriting' || data.status === 'pending') {
      startPolling()
    }
  } catch (e) {
    ElMessage.error('加载改写结果失败')
  } finally {
    loading.value = false
  }
}

function startPolling() {
  if (pollTimer) return
  pollTimer = setInterval(async () => {
    try {
      const data = await rewriteApi.get(rewriteId)
      rewrite.value = data
      if (data.status === 'done' || data.status === 'failed') {
        stopPolling()
        if (data.status === 'done') {
          editTitle.value = data.title || ''
          editContent.value = data.content || ''
        }
      }
    } catch {}
  }, 2000)
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

async function handleSave() {
  saving.value = true
  try {
    await rewriteApi.update(rewriteId, { title: editTitle.value, content: editContent.value })
    ElMessage.success('已保存')
  } catch {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

async function handleRewrite() {
  rewriting.value = true
  try {
    const newRewrite = await rewriteApi.create(articleId, {
      context_description: rewriteForm.value.context_description || undefined,
    })
    showRewriteDialog.value = false
    router.replace(`/articles/${articleId}/rewrite/${newRewrite.id}/preview`)
  } catch {
    ElMessage.error('创建改写任务失败')
  } finally {
    rewriting.value = false
  }
}

async function loadPlatforms() {
  try {
    const list = await publishApi.platforms()
    platforms.value = list
  } catch {}
}

async function handlePublish() {
  if (!selectedPlatforms.value.length) {
    ElMessage.warning('请选择至少一个发布平台')
    return
  }
  publishing.value = true
  try {
    await rewriteApi.update(rewriteId, { title: editTitle.value, content: editContent.value })
    await publishApi.publish(rewriteId, selectedPlatforms.value)
    ElMessage.success('发布任务已提交')
    showPublishPanel.value = false
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '发布失败')
  } finally {
    publishing.value = false
  }
}

async function copyHtml() {
  const titleHtml = editTitle.value
    ? `<h1 style="font-size:22px;font-weight:bold;margin:0 0 16px;color:#1a1a1a;">${editTitle.value}</h1>\n`
    : ''
  const html = titleHtml + previewHtml.value
  try {
    // Write as text/html so paste into WeChat editor renders styled content
    await navigator.clipboard.write([
      new ClipboardItem({ 'text/html': new Blob([html], { type: 'text/html' }) }),
    ])
    ElMessage.success('HTML 已复制到剪贴板')
  } catch {
    // Fallback for browsers that don't support ClipboardItem
    try {
      await navigator.clipboard.writeText(html)
      ElMessage.success('HTML 已复制（纯文本格式）')
    } catch {
      ElMessage.error('复制失败，请手动复制')
    }
  }
}

onMounted(() => {
  load()
  loadPlatforms()
})

onUnmounted(stopPolling)
</script>

<style scoped>
.layout { height: 100vh; }
.sidebar { background: #304156; }
.logo { color: #fff; font-size: 15px; font-weight: bold; padding: 18px 12px; text-align: center; }

.main-area {
  display: flex;
  flex-direction: column;
  padding: 16px;
  overflow: hidden;
  height: 100vh;
  box-sizing: border-box;
}

.status-center {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex: 1;
  gap: 16px;
  color: #606266;
}

.spinning {
  animation: spin 1.2s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }

.editor-layout {
  display: flex;
  gap: 12px;
  flex: 1;
  min-height: 0;
}

.pane {
  flex: 1;
  display: flex;
  flex-direction: column;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  overflow: hidden;
  min-width: 0;
}

.pane-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  background: #f5f7fa;
  border-bottom: 1px solid #e4e7ed;
  font-size: 13px;
  font-weight: 500;
  color: #303133;
  flex-shrink: 0;
}

.title-row {
  padding: 8px 12px 0;
  flex-shrink: 0;
}

.md-editor {
  flex: 1;
  resize: none;
  border: none;
  outline: none;
  padding: 12px;
  font-family: 'Menlo', 'Monaco', 'Consolas', monospace;
  font-size: 13px;
  line-height: 1.6;
  color: #303133;
  background: #fff;
  overflow-y: auto;
}

.publish-panel {
  padding: 12px;
  border-bottom: 1px solid #e4e7ed;
  background: #fdf6ec;
  flex-shrink: 0;
}

.preview-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  background: #ebebeb;
}

.preview-card {
  background: #fff;
  max-width: 560px;
  margin: 0 auto;
  padding: 20px 20px 24px;
  border-radius: 2px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.12);
}

.preview-title {
  font-size: 20px;
  font-weight: bold;
  color: #1a1a1a;
  margin-bottom: 16px;
  line-height: 1.4;
  word-break: break-word;
}

.wechat-preview {
  font-size: 15px;
  line-height: 1.75;
  color: #333;
  word-break: break-word;
}
</style>
