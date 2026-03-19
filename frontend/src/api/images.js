import http from './index'

export const imagesApi = {
  blocks: (articleId) => http.get(`/articles/${articleId}/blocks`),
  keep: (url, articleId) => http.post('/images/keep', { url, article_id: articleId }),
  crop: (dataUrl, articleId) => http.post('/images/crop', { data_url: dataUrl, article_id: articleId }),
  recognize: (localUrl, type) => http.post('/images/recognize', { local_url: localUrl, type }),
}
