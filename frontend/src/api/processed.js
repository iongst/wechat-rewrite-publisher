import http from './index'

export const processedApi = {
  save: (articleId, contentBlocks) =>
    http.post(`/articles/${articleId}/processed`, { content_blocks: contentBlocks }),
  get: (articleId) => http.get(`/articles/${articleId}/processed`),
}
