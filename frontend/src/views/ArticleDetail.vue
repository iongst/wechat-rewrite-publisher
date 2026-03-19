<template>
  <el-container class="layout">
    <!-- Sidebar -->
    <el-aside width="180px" class="sidebar">
      <div class="logo">公众号助手</div>
      <el-menu :default-active="'/articles'" router>
        <el-menu-item index="/articles">
          <el-icon><Document /></el-icon>文章列表
        </el-menu-item>
        <el-menu-item index="/history">
          <el-icon><Clock /></el-icon>发布历史
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-main class="main" v-loading="loading">
      <!-- Header -->
      <div class="top-bar">
        <el-page-header @back="$router.back()" :content="article?.title || '文章详情'" />
        <div style="display:flex;gap:8px">
          <el-button type="primary" :loading="saving" @click="handleSave" :disabled="!contentBlocks.length">
            保存规整结果
          </el-button>
          <el-button type="success" :disabled="!contentBlocks.length" @click="showRewriteDialog = true">
            开始改写
          </el-button>
        </div>
      </div>

      <!-- Two-column workspace -->
      <el-row :gutter="16" class="workspace" v-if="contentBlocks.length">
        <!-- LEFT: Annotation -->
        <el-col :span="12" style="height:100%">
          <el-card class="panel">
            <template #header>
              <span>原文标注</span>
              <el-tag size="small" style="margin-left:8px" v-if="article">
                {{ article.account_name || '公众号' }}
              </el-tag>
            </template>
            <div class="blocks-scroll">
              <div v-for="block in contentBlocks" :key="block.id" class="block">
                <!-- Text block -->
                <div v-if="block.type === 'text'" class="text-block" v-html="block.content" />

                <!-- Image block -->
                <div v-else class="image-block">
                  <div class="img-wrapper">
                    <img :src="block.url" alt="" class="article-img" />
                    <div v-if="processingSet.has(block.id)" class="img-loading">
                      <el-icon class="is-loading"><Loading /></el-icon>
                    </div>
                    <div v-else-if="block.action" class="img-badge">
                      <el-tag size="small" :type="actionTagType(block.action)">
                        {{ actionLabel(block.action) }}
                      </el-tag>
                    </div>
                  </div>
                  <div class="img-actions">
                    <el-button
                      size="small"
                      :loading="processingSet.has(block.id)"
                      @click="handleKeep(block)"
                    >保留原图</el-button>
                    <el-button
                      size="small"
                      type="warning"
                      :loading="processingSet.has(block.id)"
                      @click="openCrop(block)"
                    >裁剪图片</el-button>
                    <el-button
                      size="small"
                      type="primary"
                      :loading="processingSet.has(block.id)"
                      @click="openRecognize(block)"
                    >识别图片</el-button>
                    <el-button
                      size="small"
                      type="danger"
                      :disabled="processingSet.has(block.id)"
                      @click="handleDeleteBlock(block)"
                    >删除图片</el-button>
                  </div>
                </div>
              </div>
            </div>
          </el-card>
        </el-col>

        <!-- RIGHT: Preview -->
        <el-col :span="12" style="height:100%">
          <el-card class="panel">
            <template #header>规整预览</template>
            <div class="blocks-scroll preview">
              <template v-for="block in contentBlocks" :key="block.id">
                <div v-if="block.type === 'text'" class="text-block" v-html="block.content" />

                <div
                  v-else-if="block.action === 'recognize' && block.recognized_content"
                  class="recognized-block"
                  v-html="renderRecognized(block)"
                />

                <img
                  v-else-if="block.local_url"
                  :src="block.local_url"
                  class="article-img"
                />

                <img
                  v-else
                  :src="block.url"
                  class="article-img preview-img-placeholder"
                />
              </template>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <el-empty v-else-if="!loading" description="文章内容尚未抓取或加载失败" />
    </el-main>
  </el-container>

  <!-- Rewrite Dialog -->
  <el-dialog v-model="showRewriteDialog" title="开始改写" width="460px">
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
      <el-button type="primary" :loading="rewriting" @click="handleStartRewrite">开始改写</el-button>
    </template>
  </el-dialog>

  <!-- Crop Modal -->
  <ImageCropModal
    v-model="cropModal.visible"
    :image-url="cropModal.imageUrl"
    @confirm="handleCropConfirm"
  />

  <!-- Recognize Dialog -->
  <el-dialog v-model="recognizeModal.visible" title="识别图片内容" width="360px">
    <p style="margin-bottom:16px">选择识别类型：</p>
    <el-radio-group v-model="recognizeModal.type">
      <el-radio value="text">文本（提取文字）</el-radio>
      <el-radio value="table">表格（转 Markdown）</el-radio>
    </el-radio-group>
    <template #footer>
      <el-button @click="recognizeModal.visible = false">取消</el-button>
      <el-button type="primary" :loading="recognizeModal.loading" @click="handleRecognizeConfirm">
        开始识别
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { parseMarkdown } from '../utils/wechatRenderer'
import { articlesApi } from '../api/articles'
import { imagesApi } from '../api/images'
import { processedApi } from '../api/processed'
import { rewriteApi } from '../api/rewrite'
import ImageCropModal from '../components/ImageCropModal.vue'

const route = useRoute()
const router = useRouter()
const articleId = Number(route.params.id)

const loading = ref(false)
const saving = ref(false)
const rewriting = ref(false)
const showRewriteDialog = ref(false)
const article = ref(null)
const contentBlocks = ref([])
const processingSet = reactive(new Set())

const cropModal = reactive({ visible: false, imageUrl: '', targetBlock: null })
const recognizeModal = reactive({ visible: false, type: 'text', targetBlock: null, loading: false })
const rewriteForm = reactive({ tone: 'professional', length: 'same', context_description: '' })

function actionLabel(action) {
  return { keep: '已保留', crop: '已裁剪', recognize: '已识别' }[action] || ''
}
function actionTagType(action) {
  return { keep: 'success', crop: 'warning', recognize: 'primary' }[action] || ''
}

function renderRecognized(block) {
  if (!block.recognized_content) return ''
  return parseMarkdown(block.recognized_content)
}

function setProcessing(block, val) {
  if (val) processingSet.add(block.id)
  else processingSet.delete(block.id)
}

async function load() {
  loading.value = true
  try {
    const [art, blocks] = await Promise.all([
      articlesApi.get(articleId),
      imagesApi.blocks(articleId),
    ])
    article.value = art
    contentBlocks.value = blocks

    // Restore previously saved processed state
    try {
      const saved = await processedApi.get(articleId)
      contentBlocks.value = saved.content_blocks
    } catch {
      // No saved result yet
    }
  } catch {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

async function handleKeep(block) {
  setProcessing(block, true)
  try {
    const res = await imagesApi.keep(block.url, articleId)
    block.local_url = res.local_url
    block.action = 'keep'
  } catch {
    ElMessage.error('下载失败')
  } finally {
    setProcessing(block, false)
  }
}

function openCrop(block) {
  cropModal.imageUrl = block.url
  cropModal.targetBlock = block
  cropModal.visible = true
}

async function handleCropConfirm(dataUrl) {
  const block = cropModal.targetBlock
  if (!block) return
  setProcessing(block, true)
  try {
    const res = await imagesApi.crop(dataUrl, articleId)
    block.local_url = res.local_url
    block.action = 'crop'
  } catch {
    ElMessage.error('保存裁剪图片失败')
  } finally {
    setProcessing(block, false)
  }
}

function openRecognize(block) {
  recognizeModal.targetBlock = block
  recognizeModal.type = 'text'
  recognizeModal.visible = true
}

async function handleRecognizeConfirm() {
  const block = recognizeModal.targetBlock
  if (!block) return

  // Auto-download first if no local copy
  if (!block.local_url) {
    setProcessing(block, true)
    try {
      const res = await imagesApi.keep(block.url, articleId)
      block.local_url = res.local_url
    } catch {
      ElMessage.error('下载图片失败，无法识别')
      setProcessing(block, false)
      return
    } finally {
      setProcessing(block, false)
    }
  }

  recognizeModal.loading = true
  setProcessing(block, true)
  try {
    const res = await imagesApi.recognize(block.local_url, recognizeModal.type)
    block.recognized_content = res.content
    block.recognized_type = recognizeModal.type
    block.action = 'recognize'
    recognizeModal.visible = false
    ElMessage.success('识别完成')
  } catch {
    ElMessage.error('识别失败')
  } finally {
    recognizeModal.loading = false
    setProcessing(block, false)
  }
}

function handleDeleteBlock(block) {
  const idx = contentBlocks.value.findIndex(b => b.id === block.id)
  if (idx !== -1) contentBlocks.value.splice(idx, 1)
}

async function handleSave() {
  saving.value = true
  try {
    await processedApi.save(articleId, contentBlocks.value)
    ElMessage.success('规整结果已保存')
  } catch {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

async function handleStartRewrite() {
  rewriting.value = true
  try {
    const newRewrite = await rewriteApi.create(articleId, {
      context_description: rewriteForm.context_description || undefined,
    })
    showRewriteDialog.value = false
    router.push(`/articles/${articleId}/rewrite/${newRewrite.id}/preview`)
  } catch {
    ElMessage.error('创建改写任务失败')
  } finally {
    rewriting.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.layout { height: 100vh; overflow: hidden; }
.sidebar { background: #304156; flex-shrink: 0; }
.logo { color: #fff; font-size: 15px; font-weight: bold; padding: 18px 12px; text-align: center; }

.main { display: flex; flex-direction: column; padding: 16px; overflow: hidden; height: 100%; box-sizing: border-box; }
.top-bar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; flex-shrink: 0; }

.workspace { flex: 1; overflow: hidden; min-height: 0; }
.workspace .el-col { height: 100%; }

.panel { height: 100%; display: flex; flex-direction: column; }
.panel :deep(.el-card__body) { flex: 1; overflow: hidden; padding: 0; height: 0; }
.blocks-scroll { height: 100%; overflow-y: auto; padding: 12px 16px; box-sizing: border-box; }

.block { margin-bottom: 16px; }

.text-block { font-size: 14px; line-height: 1.8; color: #333; }
.text-block :deep(img) { max-width: 100%; }
.text-block :deep(p) { margin: 4px 0; }

.image-block { border: 1px solid #e4e7ed; border-radius: 6px; overflow: hidden; }
.img-wrapper { position: relative; background: #f5f7fa; }
.article-img { width: 100%; display: block; }
.img-loading {
  position: absolute; inset: 0; display: flex; align-items: center;
  justify-content: center; background: rgba(0,0,0,0.35); font-size: 32px; color: #fff;
}
.img-badge { position: absolute; top: 6px; right: 6px; }
.img-actions { padding: 8px 10px; display: flex; gap: 6px; flex-wrap: wrap; background: #fafafa; }

.preview .article-img { width: 100%; display: block; margin-bottom: 8px; border-radius: 4px; }
.preview-img-placeholder { opacity: 0.5; }

.recognized-block {
  background: #f0f9eb;
  border-left: 3px solid #67c23a;
  padding: 10px 14px;
  font-size: 14px;
  line-height: 1.8;
  margin-bottom: 8px;
  border-radius: 0 4px 4px 0;
}
.recognized-block :deep(p) { margin: 2px 0; }
.recognized-block :deep(table) { border-collapse: collapse; width: 100%; font-size: 13px; }
.recognized-block :deep(th),
.recognized-block :deep(td) { border: 1px solid #ccc; padding: 4px 8px; text-align: left; }
.recognized-block :deep(th) { background: #f5f7fa; font-weight: 600; }
</style>
