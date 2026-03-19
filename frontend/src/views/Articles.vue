<template>
  <el-container class="layout">
    <el-aside width="200px" class="sidebar">
      <div class="logo">公众号助手</div>
      <el-menu :default-active="$route.path" router>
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
      <el-card class="submit-card">
        <template #header>
          <span>抓取公众号文章</span>
        </template>
        <el-form @submit.prevent="handleSubmit" inline>
          <el-form-item label="文章链接" style="flex: 1">
            <el-input
              v-model="inputUrl"
              placeholder="粘贴微信公众号文章链接..."
              clearable
              style="width: 500px"
            />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :loading="submitting" native-type="submit">
              开始抓取
            </el-button>
          </el-form-item>
        </el-form>
      </el-card>

      <el-card class="list-card">
        <template #header>
          <div class="card-header">
            <span>文章列表</span>
            <el-button size="small" @click="loadArticles">刷新</el-button>
          </div>
        </template>

        <el-table :data="articles" v-loading="loading" stripe>
          <el-table-column label="标题" prop="title" min-width="200">
            <template #default="{ row }">
              <router-link :to="`/articles/${row.id}`" class="title-link">
                {{ row.title }}
              </router-link>
            </template>
          </el-table-column>
          <el-table-column label="公众号" prop="account_name" width="140" />
          <el-table-column label="状态" prop="status" width="100">
            <template #default="{ row }">
              <el-tag :type="statusType(row.status)">{{ statusLabel(row.status) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="抓取时间" width="170">
            <template #default="{ row }">
              {{ dayjs(row.created_at).format('YYYY-MM-DD HH:mm') }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="120">
            <template #default="{ row }">
              <el-button size="small" text type="danger" @click="handleDelete(row.id)">
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>

        <el-pagination
          class="pagination"
          v-model:current-page="page"
          :page-size="pageSize"
          :total="total"
          layout="total, prev, pager, next"
          @current-change="loadArticles"
        />
      </el-card>
    </el-main>
  </el-container>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import { articlesApi } from '../api/articles'

const inputUrl = ref('')
const submitting = ref(false)
const loading = ref(false)
const articles = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 20

const statusType = (s) => ({ pending: 'info', scraping: 'warning', scraped: 'success', failed: 'danger' }[s] || '')
const statusLabel = (s) => ({ pending: '待抓取', scraping: '抓取中', scraped: '已完成', failed: '失败' }[s] || s)

async function loadArticles() {
  loading.value = true
  try {
    const res = await articlesApi.list(page.value, pageSize)
    articles.value = res.items
    total.value = res.total
  } finally {
    loading.value = false
  }
}

async function handleSubmit() {
  if (!inputUrl.value.trim()) return
  submitting.value = true
  try {
    await articlesApi.create(inputUrl.value.trim())
    ElMessage.success('抓取任务已提交')
    inputUrl.value = ''
    await loadArticles()
  } finally {
    submitting.value = false
  }
}

async function handleDelete(id) {
  await ElMessageBox.confirm('确认删除该文章？', '提示', { type: 'warning' })
  await articlesApi.remove(id)
  ElMessage.success('已删除')
  await loadArticles()
}

onMounted(loadArticles)
</script>

<style scoped>
.layout { height: 100vh; }
.sidebar { background: #304156; }
.logo { color: #fff; font-size: 16px; font-weight: bold; padding: 20px; text-align: center; }
.submit-card { margin-bottom: 20px; }
.list-card { }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.title-link { color: #409eff; text-decoration: none; }
.title-link:hover { text-decoration: underline; }
.pagination { margin-top: 16px; justify-content: flex-end; }
</style>
