import axios from 'axios'

export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000/api').replace(/\/$/, '')

const client = axios.create({ baseURL: API_URL, timeout: 30000 })

let authToken = null
let onUnauthorized = null

export function setAuthToken(token) {
  authToken = token
}

export function setUnauthorizedHandler(handler) {
  onUnauthorized = handler
}

client.interceptors.request.use((config) => {
  if (authToken) config.headers.Authorization = `Bearer ${authToken}`
  return config
})

client.interceptors.response.use(
  (response) => response,
  (error) => {
    const isLogin = error.config?.url?.endsWith('/auth/login')
    if (error.response?.status === 401 && !isLogin && onUnauthorized) onUnauthorized()
    return Promise.reject(error)
  },
)

export function getErrorMessage(error) {
  if (error?.response) {
    const detail = error.response.data?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg
    return `El servidor respondió con el código ${error.response.status}.`
  }
  if (error?.code === 'ECONNABORTED') return 'El servidor tardó demasiado en responder.'
  return `No se pudo conectar con el backend en ${API_URL}. Verifique que esté en ejecución.`
}

export const api = {
  login: (username, password) => client.post('/auth/login', { username, password }).then((r) => r.data),
  register: (name, email, password) => client.post('/auth/register', { name, email, password }).then((r) => r.data),
  authProviders: () => client.get('/auth/providers').then((r) => r.data),
  googleLoginStart: () => client.post('/auth/google/start').then((r) => r.data.authorization_url),
  me: () => client.get('/auth/me').then((r) => r.data),
  health: () => client.get('/health').then((r) => r.data),
  analyze: (payload) => client.post('/analyze', payload).then((r) => r.data),
  listAnalyses: (params) => client.get('/analyses', { params }).then((r) => r.data),
  getAnalysis: (id) => client.get(`/analyses/${id}`).then((r) => r.data),
  deleteAnalysis: (id) => client.delete(`/analyses/${id}`),
  stats: (days = 30) =>
    client.get('/stats', { params: { days, tz_offset: new Date().getTimezoneOffset() } }).then((r) => r.data),
  modelInfo: () => client.get('/model/info').then((r) => r.data),
  modelMetrics: () => client.get('/model/metrics').then((r) => r.data),
  mailboxStatus: () => client.get('/mailbox/status').then((r) => r.data),
  googleStart: () => client.post('/mailbox/google/start').then((r) => r.data.authorization_url),
  setupStatus: () => client.get('/setup/status').then((r) => r.data),
  saveGoogleCredentials: (clientId, clientSecret) =>
    client
      .post('/setup/google', { client_id: clientId, client_secret: clientSecret }, { timeout: 60000 })
      .then((r) => r.data),
  deleteGoogleCredentials: () => client.delete('/setup/google'),
  composeCheck: (subject, body) => client.post('/compose/check', { subject, body }).then((r) => r.data),
  composeSend: (payload) => client.post('/compose/send', payload, { timeout: 60000 }).then((r) => r.data),
  composeSent: () => client.get('/compose/sent').then((r) => r.data),
  unlinkMailbox: () => client.delete('/mailbox/account'),
  // La sincronización descarga y analiza varios correos: se permite más tiempo.
  mailboxSync: () => client.post('/mailbox/sync', null, { timeout: 120000 }).then((r) => r.data),
  // La imagen se pide con el token y se muestra como blob (una etiqueta <img> no envía cabeceras).
  confusionMatrixBlob: () => client.get('/model/confusion-matrix.png', { responseType: 'blob' }).then((r) => r.data),
  docsUrl: API_URL.replace(/\/api$/, '') + '/docs',
}
