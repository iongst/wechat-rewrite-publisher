import http from './index'

export const settingsApi = {
  get: () => http.get('/settings'),
  update: (data) => http.put('/settings', data),
}
