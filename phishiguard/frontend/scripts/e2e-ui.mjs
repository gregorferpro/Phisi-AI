// Prueba funcional de la interfaz en un navegador real (Microsoft Edge en modo headless).
// Requiere backend (uvicorn) y frontend (npm run dev) en ejecución. Crea análisis reales
// con los correos de demostración, comprueba el flujo completo y guarda capturas en evidence/.
//   npm run test:e2e
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const BASE_URL = process.env.FRONTEND_URL || 'http://localhost:5173'
const EVIDENCE_DIR = resolve(dirname(fileURLToPath(import.meta.url)), '../../evidence')
const SHOTS_DIR = resolve(EVIDENCE_DIR, 'screenshots')
mkdirSync(SHOTS_DIR, { recursive: true })

const steps = []
const browser = await chromium.launch({ channel: 'msedge', headless: true })
const context = await browser.newContext({ viewport: { width: 1440, height: 960 }, colorScheme: 'light' })
const page = await context.newPage()

async function step(name, fn) {
  try {
    const detail = await fn()
    steps.push({ step: name, ok: true, detail: detail ?? null })
    console.log(`  OK    ${name}${detail ? ` — ${typeof detail === 'string' ? detail : JSON.stringify(detail)}` : ''}`)
  } catch (error) {
    steps.push({ step: name, ok: false, detail: error.message.split('\n')[0] })
    console.log(`  FALLO ${name} — ${error.message.split('\n')[0]}`)
    const waitingFor = error.message.split('\n').find((line) => line.includes('waiting for'))
    if (waitingFor) console.log(`        ${waitingFor.trim()}`)
    await page.screenshot({ path: resolve(SHOTS_DIR, `FALLO_${steps.length}.png`) }).catch(() => {})
  }
}

const shot = (file, fullPage = true) => page.screenshot({ path: resolve(SHOTS_DIR, file), fullPage })
const settle = () => page.waitForTimeout(700)
// Las gráficas de Recharts se animan al montarse; se espera a que terminen antes de capturar.
const settleCharts = () => page.waitForTimeout(2500)

async function analyzeCurrentForm() {
  const [response] = await Promise.all([
    page.waitForResponse((r) => r.url().endsWith('/api/analyze') && r.request().method() === 'POST'),
    page.getByRole('button', { name: 'Analizar con IA' }).click(),
  ])
  const data = await response.json()
  await page.getByText('Clasificación del modelo').waitFor()
  await settle()
  return data
}

console.log(`Prueba E2E contra ${BASE_URL}\n`)

await step('Sin sesión redirige al login', async () => {
  await page.goto(`${BASE_URL}/historial`)
  await page.waitForURL('**/login')
  await page.getByRole('heading', { name: 'Iniciar sesión' }).waitFor()
  await settle()
  await shot('00_login.png', false)
  return page.url()
})

await step('Login: «Continuar con Google» lleva a Google (solo nombre y correo)', async () => {
  const google = page.getByRole('button', { name: 'Continuar con Google' })
  if (!(await google.waitFor({ timeout: 4000 }).then(() => true, () => false))) return 'Google sin configurar: el botón no se muestra'
  let googleUrl = null
  await page.route('https://accounts.google.com/**', (route) => {
    googleUrl = new URL(route.request().url())
    return route.fulfill({ status: 200, contentType: 'text/html', body: '<p>Google (simulado)</p>' })
  })
  await google.click()
  await page.waitForURL('https://accounts.google.com/**')
  await page.unroute('https://accounts.google.com/**')
  if (googleUrl.searchParams.get('scope') !== 'openid email profile') throw new Error(`scope inesperado: ${googleUrl.searchParams.get('scope')}`)
  await page.goto(`${BASE_URL}/historial`)
  await page.waitForURL('**/login')
  return 'redirige a accounts.google.com con scope «openid email profile»'
})

await step('Crear cuenta nueva y ver solo sus propios datos', async () => {
  const email = `estudiante${Date.now()}@example.com`
  await page.getByRole('button', { name: 'Regístrese' }).click()
  await page.getByRole('heading', { name: 'Crear cuenta' }).waitFor()
  await page.fill('#name', 'Estudiante de Prueba')
  await page.fill('#email', email)
  await page.fill('#password', 'clave-segura-123')
  await page.fill('#confirm', 'otra-distinta')
  await page.locator('form').getByRole('button', { name: 'Crear cuenta' }).click()
  await page.getByText('Las contraseñas no coinciden.').waitFor()
  await page.fill('#confirm', 'clave-segura-123')
  await settle()
  await shot('00_registro.png', false)
  await page.locator('form').getByRole('button', { name: 'Crear cuenta' }).click()
  await page.waitForURL((url) => url.pathname === '/historial')
  await page.getByText('Bienvenido, Estudiante').first().waitFor()
  const dialog = page.getByRole('dialog')
  if (await dialog.waitFor({ timeout: 3000 }).then(() => true, () => false)) await dialog.getByRole('button', { name: 'Ahora no' }).click()
  await page.getByText('El historial está vacío').waitFor()
  await page.getByRole('button', { name: 'Menú de usuario' }).click()
  await page.getByRole('button', { name: 'Cerrar sesión' }).click()
  await page.waitForURL('**/login')
  await page.goto(`${BASE_URL}/historial`)
  await page.waitForURL('**/login')
  return `cuenta ${email} creada; historial propio vacío; sesión cerrada`
})

await step('Login con contraseña incorrecta muestra error', async () => {
  await page.fill('#email', 'admin')
  await page.fill('#password', 'incorrecta')
  await page.getByRole('button', { name: 'Ingresar' }).click()
  await page.getByText('Usuario o contraseña incorrectos.').waitFor()
})

let gmailModalShown = false
let googleConfigured = true
await step('Login admin/admin y configuración inicial (primera vez)', async () => {
  await page.fill('#password', 'admin')
  await page.getByRole('button', { name: 'Ingresar' }).click()
  await page.waitForURL((url) => url.pathname === '/historial')
  const modal = page.getByRole('dialog')
  const setupShown = await modal.getByText('Configuremos PhishiGuard (solo la primera vez)').waitFor({ timeout: 8000 }).then(() => true, () => false)
  if (!setupShown) return 'Google ya configurado: no se muestra la configuración inicial'
  googleConfigured = false
  await settle()
  await shot('00a_setup_inicio.png', false)
  const titles = ['Cree un proyecto en Google Cloud', 'Active la Gmail API', 'Configure la pantalla de consentimiento',
    'Permita que cualquiera vincule su Gmail con un clic', 'Cree el cliente (las llaves de PhishiGuard)']
  await modal.getByRole('button', { name: 'Empezar' }).click()
  for (const [index, title] of titles.entries()) {
    await modal.getByText(title).waitFor()
    if (index === 4) {
      await modal.getByText('http://localhost:8000/api/mailbox/google/callback').waitFor()
      await settle()
      await shot('00b_setup_cliente.png', false)
    }
    await modal.getByRole('button', { name: 'Ya lo hice' }).click()
  }
  await modal.getByText('Pegue el ID y el secreto del cliente').waitFor()
  await page.fill('#google-client-id', 'no-es-un-id')
  await page.fill('#google-client-secret', 'GOCSPX-ficticio-123')
  await modal.getByRole('button', { name: 'Comprobar y guardar' }).click()
  await modal.getByText('debe terminar en .apps.googleusercontent.com').waitFor()
  // Credenciales con formato correcto pero inexistentes: el backend las comprueba con Google de verdad.
  await page.fill('#google-client-id', '000000000000-phishiguarde2eprueba.apps.googleusercontent.com')
  await modal.getByRole('button', { name: 'Comprobar y guardar' }).click()
  const googleAnswer = await modal.locator('[class*="border-rose"]').last().textContent({ timeout: 30000 })
  await settle()
  await shot('00c_setup_credenciales.png', false)
  await modal.getByRole('button', { name: 'Configurar más tarde' }).click()
  await modal.waitFor({ state: 'detached' })
  return `asistente recorrido (8 pasos); respuesta real de Google a credenciales ficticias: «${googleAnswer.trim()}»`
})

await step('Asistente para vincular Gmail (si Google está configurado)', async () => {
  if (!googleConfigured) return 'omitido: Google sin configurar en este servidor'
  const modal = page.getByRole('dialog')
  gmailModalShown = await modal
    .getByText('Proteja su bandeja de Gmail')
    .waitFor({ timeout: 8000 })
    .then(() => true, () => false)
  if (!gmailModalShown) return 'sesión iniciada (Gmail ya vinculado o aviso descartado)'
  const googleButton = modal.getByRole('button', { name: 'Vincular Gmail' })
  const configured = await googleButton.waitFor({ timeout: 3000 }).then(() => true, () => false)
  if (!configured) await modal.getByText('El administrador aún no configuró la conexión con Google').waitFor()
  await settle()
  await shot('00b_modal_gmail.png', false)
  if (!configured) {
    await modal.getByRole('button', { name: 'Ahora no' }).click()
    await modal.waitFor({ state: 'detached' })
    return 'asistente mostrado tras el login; Google OAuth no configurado en este servidor (aviso visible)'
  }
  // Se intercepta la navegación a Google para comprobar la URL sin iniciar sesión de verdad.
  let googleUrl = null
  await page.route('https://accounts.google.com/**', (route) => {
    googleUrl = new URL(route.request().url())
    return route.fulfill({ status: 200, contentType: 'text/html', body: '<p>Pantalla de Google (simulada)</p>' })
  })
  await googleButton.click()
  await page.waitForURL('https://accounts.google.com/**')
  await page.unroute('https://accounts.google.com/**')
  const params = googleUrl.searchParams
  const scopes = (params.get('scope') || '').split(' ')
  if (!scopes.includes('https://www.googleapis.com/auth/gmail.modify') || !scopes.includes('https://www.googleapis.com/auth/gmail.send') || !params.get('state')) {
    throw new Error(`URL de Google inesperada: ${googleUrl}`)
  }
  await page.goto(`${BASE_URL}/historial`)
  return `«Vincular Gmail» (un clic) redirige a accounts.google.com (permisos gmail.modify + gmail.send, PKCE ${params.get('code_challenge_method')})`
})

await step('Retorno desde Google con error muestra el motivo', async () => {
  await page.goto(`${BASE_URL}/configuracion?gmail=error&motivo=${encodeURIComponent('Se canceló el permiso en la ventana de Google.')}`)
  const modal = page.getByRole('dialog')
  await modal.getByText('No se pudo vincular la cuenta').waitFor()
  await modal.getByText('Se canceló el permiso en la ventana de Google.').waitFor()
  await settle()
  await shot('00c_modal_gmail_error.png', false)
  await modal.getByRole('button', { name: 'Cerrar', exact: true }).click()
  if (page.url().includes('gmail=')) throw new Error('La URL conserva los parámetros de retorno')
})

await step('Retorno «vinculado» falso no muestra éxito', async () => {
  await page.goto(`${BASE_URL}/configuracion?gmail=vinculado`)
  await page.getByRole('dialog').getByText('No se encontró ninguna cuenta vinculada').waitFor()
  await page.getByRole('dialog').getByRole('button', { name: 'Finalizar' }).click()
})

await step('Dashboard carga (estado vacío o con datos)', async () => {
  await page.goto(BASE_URL)
  await page.getByText('Correos analizados').first().waitFor()
  await page.getByText('Precisión del modelo').waitFor({ timeout: 15000 })
  await settle()
  const empty = await page.getByText('Aún no hay análisis registrados').isVisible()
  if (empty) await shot('01_dashboard_vacio.png')
  return empty ? 'estado vacío mostrado' : 'con datos'
})

await step('Validación de campos en el formulario', async () => {
  await page.goto(`${BASE_URL}/analizar`)
  await page.getByRole('button', { name: 'Analizar con IA' }).click()
  await page.getByText('Ingrese el contenido del correo.').waitFor()
  await page.fill('#sender', 'no-es-un-correo')
  await page.fill('#body', 'Contenido suficiente para analizar')
  await page.getByRole('button', { name: 'Analizar con IA' }).click()
  await page.getByText('La dirección no tiene un formato de correo válido.').waitFor()
  await shot('02_validacion_formulario.png', false)
  await page.getByRole('button', { name: 'Limpiar' }).click()
  return 'mensajes de validación visibles; no se envió la petición'
})

const predictions = {}
await step('Analizar ejemplo sospechoso (campos)', async () => {
  await page.getByRole('button', { name: 'Ejemplo sospechoso' }).click()
  const data = await analyzeCurrentForm()
  predictions.sospechoso = { label: data.label, p: data.phishing_probability, risk: data.risk_level, id: data.id }
  await shot('03_analisis_ejemplo_sospechoso.png')
  return predictions.sospechoso
})

await step('Analizar ejemplo legítimo (campos)', async () => {
  await page.getByRole('button', { name: 'Ejemplo legítimo' }).click()
  const data = await analyzeCurrentForm()
  predictions.legitimo = { label: data.label, p: data.phishing_probability, risk: data.risk_level, id: data.id }
  await shot('04_analisis_ejemplo_legitimo.png')
  return predictions.legitimo
})

await step('Correo completo pegado y sin guardar el cuerpo (privacidad)', async () => {
  await page.getByRole('button', { name: 'Correo completo' }).click()
  await page.getByRole('button', { name: 'Ejemplo sospechoso' }).click()
  await page.getByLabel('Guardar el contenido completo en el historial').uncheck()
  const data = await analyzeCurrentForm()
  if (data.body !== null || data.body_stored !== false) throw new Error('El cuerpo se almacenó')
  if (data.sender !== 'security-alert@paypa1-support.com') throw new Error(`Remitente extraído: ${data.sender}`)
  await page.getByText('No (privacidad)').waitFor()
  await shot('05_analisis_correo_completo_privacidad.png')
  return { label: data.label, p: data.phishing_probability, sender_extraido: data.sender, body_stored: data.body_stored }
})

await step('Historial: listado, búsqueda, filtro y detalle', async () => {
  await page.goto(`${BASE_URL}/historial`)
  await page.locator('tbody tr').first().waitFor()
  const rows = await page.locator('tbody tr').count()
  await settle()
  await shot('06_historial.png')
  await page.getByPlaceholder('Buscar en remitente, asunto o contenido…').fill('Thursday')
  await page.waitForResponse((r) => r.url().includes('/api/analyses?') && r.url().includes('search=Thursday'))
  await settle()
  const found = await page.locator('tbody tr').count()
  await page.getByPlaceholder('Buscar en remitente, asunto o contenido…').fill('')
  await page.getByLabel('Filtrar por resultado').selectOption('phishing')
  await page.waitForResponse((r) => r.url().includes('result=phishing'))
  await settle()
  const phishingRows = await page.locator('tbody tr').count()
  await page.getByLabel('Filtrar por resultado').selectOption('')
  await page.waitForResponse((r) => r.url().includes('/api/analyses?') && !r.url().includes('result='))
  await page.getByRole('button', { name: 'Ver detalle' }).first().click()
  await page.getByText('Explicación del modelo').waitFor()
  await settle()
  await shot('07_detalle_analisis.png', false)
  await page.getByRole('button', { name: 'Cerrar', exact: true }).click()
  return { filas: rows, busqueda_Thursday: found, filtro_phishing: phishingRows }
})

await step('Eliminar un registro desde el historial', async () => {
  await page.goto(`${BASE_URL}/analizar`)
  await page.getByRole('button', { name: 'Ejemplo legítimo' }).click()
  const created = await analyzeCurrentForm()
  const [listResponse] = await Promise.all([
    page.waitForResponse((r) => r.url().includes('/api/analyses?')),
    page.goto(`${BASE_URL}/historial`),
  ])
  const before = (await listResponse.json()).total
  await page.locator('tbody tr').first().waitFor()
  await page.getByRole('button', { name: 'Eliminar' }).first().click()
  const [, reloaded] = await Promise.all([
    page.waitForResponse((r) => r.url().endsWith(`/api/analyses/${created.id}`) && r.request().method() === 'DELETE'),
    page.waitForResponse((r) => r.url().includes('/api/analyses?')),
    page.getByRole('dialog').getByRole('button', { name: 'Eliminar' }).click(),
  ])
  const after = (await reloaded.json()).total
  await settle()
  if (after !== before - 1) throw new Error(`total antes ${before}, después ${after}`)
  if (await page.getByText(`Análisis #${created.id}`).isVisible()) throw new Error('El registro sigue visible')
  return `análisis #${created.id} eliminado (total ${before} → ${after})`
})

await step('Estadísticas', async () => {
  await page.goto(`${BASE_URL}/estadisticas`)
  await page.getByText('Evolución de análisis por día').waitFor()
  await settleCharts()
  await shot('08_estadisticas.png')
})

await step('Dashboard con datos', async () => {
  await page.goto(BASE_URL)
  await page.getByText('Análisis recientes').waitFor()
  await settleCharts()
  await shot('09_dashboard.png')
})

await step('Modelo de IA (métricas reales)', async () => {
  await page.goto(`${BASE_URL}/modelo`)
  await page.getByText('Comparación de algoritmos').waitFor()
  await settle()
  await shot('10_modelo_ia.png')
})

await step('Configuración', async () => {
  await page.goto(`${BASE_URL}/configuracion`)
  await page.getByText('Gmail vinculado, apariencia y privacidad.').waitFor()
  if (await page.getByText('Conexión con el backend').isVisible()) throw new Error('Se muestra la tarjeta técnica del backend')
  await page.getByText('Está usando las credenciales predeterminadas').waitFor()
  await settle()
  await shot('11_configuracion.png')
  const setupButton = page.getByRole('button', { name: 'Configuración inicial', exact: true })
  if (await setupButton.isVisible()) {
    await setupButton.click()
    await page.getByRole('dialog').getByText('Configuremos PhishiGuard (solo la primera vez)').waitFor()
    await page.getByRole('dialog').getByRole('button', { name: 'Configurar más tarde' }).click()
    return 'aviso de credenciales visible; «Configuración inicial» abre el asistente'
  }
  const linkButton = page.getByRole('button', { name: 'Vincular Gmail', exact: true })
  if (await linkButton.isVisible()) {
    return 'aviso de credenciales visible; botón «Vincular Gmail» de un clic visible'
  }
  return 'aviso de credenciales visible; Gmail ya vinculado'
})

await step('Redactar correo sin Gmail vinculado', async () => {
  await page.goto(`${BASE_URL}/redactar`)
  const title = googleConfigured ? 'Vincule su Gmail para enviar correos' : 'Falta la configuración inicial'
  await page.getByText(title).waitFor()
  await settle()
  await shot('11b_redactar.png', false)
  return `estado mostrado: «${title}»`
})

await step('Modo claro (el oscuro es el predeterminado)', async () => {
  await page.goto(BASE_URL)
  await page.getByText('Análisis recientes').waitFor()
  const darkByDefault = await page.evaluate(() => document.documentElement.classList.contains('dark'))
  if (!darkByDefault) throw new Error('El tema oscuro no es el predeterminado')
  await page.getByRole('button', { name: 'Menú de usuario' }).click()
  await page.getByRole('button', { name: 'Modo claro' }).click()
  await settleCharts()
  const dark = await page.evaluate(() => document.documentElement.classList.contains('dark'))
  if (dark) throw new Error('No se quitó la clase dark')
  await shot('12_dashboard_claro.png')
  await page.goto(`${BASE_URL}/analizar`)
  await page.getByRole('button', { name: 'Ejemplo sospechoso' }).click()
  await analyzeCurrentForm()
  await shot('13_analisis_claro.png')
  await page.getByRole('button', { name: 'Menú de usuario' }).click()
  await page.getByRole('button', { name: 'Modo oscuro' }).click()
})

await step('Vista móvil (responsive)', async () => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto(BASE_URL)
  await page.getByRole('navigation').last().waitFor()
  await settle()
  await shot('14_movil.png', false)
})

await step('Cerrar sesión', async () => {
  await page.setViewportSize({ width: 1440, height: 960 })
  await page.goto(BASE_URL)
  await page.getByRole('button', { name: 'Menú de usuario' }).click()
  await page.getByRole('button', { name: 'Cerrar sesión' }).click()
  await page.waitForURL('**/login')
  const session = await page.evaluate(() => localStorage.getItem('phishiguard-session'))
  if (session) throw new Error('La sesión sigue almacenada')
  return 'redirigido al login y sesión eliminada'
})

await browser.close()

const failed = steps.filter((s) => !s.ok).length
writeFileSync(
  resolve(EVIDENCE_DIR, 'e2e_results.json'),
  JSON.stringify({ executed_at: new Date().toISOString(), base_url: BASE_URL, passed: steps.length - failed, failed, steps }, null, 2),
)
console.log(failed ? `\n${failed} paso(s) fallido(s).` : `\nTodos los pasos (${steps.length}) correctos.`)
process.exit(failed ? 1 : 0)
