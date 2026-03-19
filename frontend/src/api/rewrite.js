import http from './index'

export const rewriteApi = {
  create: (articleId, config = {}) =>
    http.post('/rewrites', { article_id: articleId, config }),
  list: (articleId) => http.get('/rewrites', { params: { article_id: articleId } }),
  get: (id) => http.get(`/rewrites/${id}`),
  update: (id, data) => http.patch(`/rewrites/${id}`, data),
}
