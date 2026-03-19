import http from './index'

export const publishApi = {
  platforms: () => http.get('/publish/platforms'),
  publish: (rewriteId, platforms) =>
    http.post('/publish', { rewrite_id: rewriteId, platforms }),
  logs: (rewriteId) => http.get('/publish', { params: { rewrite_id: rewriteId } }),
}
