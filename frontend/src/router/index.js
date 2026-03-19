import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'
import Articles from '../views/Articles.vue'
import ArticleDetail from '../views/ArticleDetail.vue'
import History from '../views/History.vue'
import Settings from '../views/Settings.vue'
import RewritePreview from '../views/RewritePreview.vue'

const routes = [
  { path: '/', redirect: '/articles' },
  { path: '/articles', component: Articles, name: 'Articles' },
  { path: '/articles/:id', component: ArticleDetail, name: 'ArticleDetail' },
  { path: '/articles/:id/rewrite/:rewriteId/preview', component: RewritePreview, name: 'RewritePreview' },
  { path: '/history', component: History, name: 'History' },
  { path: '/settings', component: Settings, name: 'Settings' },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
