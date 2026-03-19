import http from './index'

export const articlesApi = {
  create: (url) => http.post('/articles', { url }),
  list: (page = 1, size = 20) => http.get('/articles', { params: { page, size } }),
  get: (id) => http.get(`/articles/${id}`),
  remove: (id) => http.delete(`/articles/${id}`),
}
