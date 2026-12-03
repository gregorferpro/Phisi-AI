// Prueba de conexión frontend-backend: usa Axios (igual que la app) y envía la cabecera
// Origin del servidor de desarrollo de Vite para comprobar también CORS.
//   npm run check:api              -> solo lecturas
//   npm run check:api -- --analyze -> además analiza un correo de prueba y lo elimina
import axios from 'axios'

const API_URL = (process.env.VITE_API_URL || 'http://localhost:8000/api').replace(/\/$/, '')
const ORIGIN = process.env.FRONTEND_ORIGIN || 'http://localhost:5173'
const client = axios.create({ baseURL: API_URL, timeout: 15000, headers: { Origin: ORIGIN } })

let failures = 0
async function check(name, fn) {
  try {
    const detail = await fn()
    console.log(`  OK    ${name}${detail ? ` — ${detail}` : ''}`)
  } catch (error) {
    failures += 1
    console.log(`  FALLO ${name} — ${error.response ? `HTTP ${error.response.status}` : error.message}`)
  }
}

console.log(`Comprobando ${API_URL} con Origin ${ORIGIN}\n`)

await check('Rutas protegidas sin sesión (401)', async () => {
  const status = await client.get('/stats').then((r) => r.status, (e) => e.response?.status)
  if (status !== 401) throw new Error(`se esperaba 401 y se recibió ${status}`)
  return 'acceso denegado sin token'
})
await check('POST /auth/login', async () => {
  const { data } = await client.post('/auth/login', {
    username: process.env.PHISHIGUARD_USER || 'admin',
    password: process.env.PHISHIGUARD_PASSWORD || 'admin',
  })
  client.defaults.headers.common.Authorization = `Bearer ${data.access_token}`
  return `sesión iniciada como ${data.username}`
})

await check('GET /health y cabecera CORS', async () => {
  const response = await client.get('/health')
  const allowed = response.headers['access-control-allow-origin']
  if (allowed !== ORIGIN) throw new Error(`CORS no permite ${ORIGIN} (recibido: ${allowed ?? 'ninguno'})`)
  if (!response.data.model_loaded) throw new Error(`modelo no cargado: ${response.data.model_error}`)
  return `modelo ${response.data.model_name}`
})
await check('GET /stats', async () => `total ${(await client.get('/stats')).data.total}`)
await check('GET /analyses', async () => `total ${(await client.get('/analyses', { params: { page_size: 1 } })).data.total}`)
await check('GET /model/info', async () => (await client.get('/model/info')).data.metadata?.model_display_name)
await check('GET /model/metrics', async () => `accuracy ${(await client.get('/model/metrics')).data.evaluation.accuracy}`)
await check('GET /mailbox/status', async () => {
  const { data } = await client.get('/mailbox/status')
  const google = data.google_configured ? 'Google OAuth configurado' : 'Google OAuth sin configurar'
  return `${google}; ${data.linked ? `Gmail vinculado (${data.user})` : 'sin Gmail vinculado'}`
})

if (process.argv.includes('--analyze')) {
  await check('POST /analyze + GET + DELETE /analyses/{id}', async () => {
    const { data } = await client.post('/analyze', {
      subject: 'Connection test',
      body: 'Automated connection test from the PhishiGuard frontend script. Please ignore.',
      store_body: false,
    })
    await client.get(`/analyses/${data.id}`)
    await client.delete(`/analyses/${data.id}`)
    return `análisis #${data.id}: ${data.label} (p=${data.phishing_probability}), eliminado`
  })
}

console.log(failures ? `\n${failures} comprobación(es) fallida(s).` : '\nConexión frontend-backend correcta.')
process.exit(failures ? 1 : 0)
