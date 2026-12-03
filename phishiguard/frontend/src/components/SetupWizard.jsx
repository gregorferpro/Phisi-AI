import { useEffect, useState } from 'react'
import {
  ArrowLeft,
  ArrowRight,
  Check,
  CircleAlert,
  CircleCheck,
  Copy,
  ExternalLink,
  Eye,
  EyeOff,
  LoaderCircle,
  Rocket,
  ShieldCheck,
} from 'lucide-react'
import { api, getErrorMessage } from '../services/api'
import { cn } from '../utils/format'
import { Alert, Modal } from './ui'

export const SETUP_LATER_KEY = 'phishiguard-setup-later'
export const CREDENTIALS_STEP = 6

const STEPS = ['Inicio', 'Proyecto', 'Gmail API', 'Consentimiento', 'Usuarios', 'Cliente', 'Credenciales', 'Listo']

function CopyValue({ value, label }) {
  const [copied, setCopied] = useState(false)
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value)
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    } catch {
      setCopied(false)
    }
  }
  return (
    <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 dark:border-cyan-300/15 dark:bg-slate-950/40">
      {label && <span className="shrink-0 text-xs text-slate-500 dark:text-slate-400">{label}</span>}
      <code className="min-w-0 flex-1 truncate font-mono text-xs text-slate-800 dark:text-slate-100" title={value}>{value}</code>
      <button type="button" onClick={copy} className="btn-ghost shrink-0 px-2 py-1 text-xs" aria-label={`Copiar ${label ?? value}`}>
        {copied ? <Check size={14} className="text-emerald-600" /> : <Copy size={14} />} {copied ? 'Copiado' : 'Copiar'}
      </button>
    </div>
  )
}

function OpenButton({ href, children }) {
  return (
    <a href={href} target="_blank" rel="noreferrer" className="btn-secondary w-full justify-between">
      {children} <ExternalLink size={15} />
    </a>
  )
}

function Steps({ items }) {
  return (
    <ol className="space-y-2">
      {items.map((item, index) => (
        <li key={index} className="flex gap-3">
          <span className="mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full bg-navy-100 text-[11px] font-semibold text-navy-700 dark:bg-slate-800/60 dark:text-navy-200">
            {index + 1}
          </span>
          <span>{item}</span>
        </li>
      ))}
    </ol>
  )
}

function Progress({ step }) {
  return (
    <div className="mb-6">
      <div className="mb-2 flex justify-between text-[11px] font-medium text-slate-500 dark:text-slate-400">
        <span>{STEPS[step]}</span>
        <span>Paso {step + 1} de {STEPS.length}</span>
      </div>
      <div className="flex gap-1">
        {STEPS.map((name, index) => (
          <span key={name} className={cn('h-1.5 flex-1 rounded-full', index <= step ? 'bg-emerald-500' : 'bg-slate-200 dark:bg-slate-800/60')} />
        ))}
      </div>
    </div>
  )
}

/**
 * Asistente de configuración inicial: guía la creación del cliente OAuth en Google Cloud
 * y guarda el ID y el secreto en el servidor (comprobados con Google).
 */
export default function SetupWizard({ open, onClose, initialStep = 0, onConfigured }) {
  const [step, setStep] = useState(initialStep)
  const [status, setStatus] = useState(null)
  const [clientId, setClientId] = useState('')
  const [clientSecret, setClientSecret] = useState('')
  const [showSecret, setShowSecret] = useState(false)
  const [saving, setSaving] = useState(false)
  const [redirecting, setRedirecting] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!open) return
    setStep(initialStep)
    setError(null)
    setClientSecret('')
    api.setupStatus().then(setStatus).catch((err) => setError(getErrorMessage(err)))
  }, [open, initialStep])

  const later = () => {
    sessionStorage.setItem(SETUP_LATER_KEY, '1')
    onClose()
  }

  const save = async (event) => {
    event.preventDefault()
    if (!clientId.trim().endsWith('.apps.googleusercontent.com')) {
      return setError('El ID de cliente debe terminar en .apps.googleusercontent.com.')
    }
    if (clientSecret.trim().length < 10) return setError('Pegue el secreto del cliente (suele empezar por GOCSPX-).')
    setSaving(true)
    setError(null)
    try {
      setStatus(await api.saveGoogleCredentials(clientId.trim(), clientSecret.trim()))
      setClientSecret('')
      setStep(STEPS.length - 1)
      onConfigured?.()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const linkGmail = async () => {
    setRedirecting(true)
    setError(null)
    try {
      window.location.assign(await api.googleStart())
    } catch (err) {
      setError(getErrorMessage(err))
      setRedirecting(false)
    }
  }

  const redirectUri = status?.redirect_uri ?? 'http://localhost:8000/api/mailbox/google/callback'
  const isLast = step === STEPS.length - 1

  const footer = (
    <div className="flex w-full flex-wrap items-center justify-between gap-2">
      {step > 0 && !isLast ? (
        <button type="button" className="btn-ghost" onClick={() => { setError(null); setStep(step - 1) }} disabled={saving}>
          <ArrowLeft size={15} /> Atrás
        </button>
      ) : <span />}
      <div className="flex gap-2">
        {!isLast && <button type="button" className="btn-secondary" onClick={later} disabled={saving}>Configurar más tarde</button>}
        {step < CREDENTIALS_STEP && (
          <button type="button" className="btn-primary" onClick={() => setStep(step + 1)}>
            {step === 0 ? 'Empezar' : 'Ya lo hice'} <ArrowRight size={15} />
          </button>
        )}
        {step === CREDENTIALS_STEP && (
          <button type="submit" form="setup-credentials" className="btn-primary" disabled={saving}>
            {saving ? <LoaderCircle size={15} className="animate-spin" /> : <ShieldCheck size={15} />}
            {saving ? 'Comprobando con Google…' : 'Comprobar y guardar'}
          </button>
        )}
        {isLast && <button type="button" className="btn-secondary" onClick={onClose}>Más tarde</button>}
      </div>
    </div>
  )

  return (
    <Modal open={open} onClose={later} title="Configuración inicial de PhishiGuard" wide footer={footer}>
      <Progress step={step} />
      <div className="space-y-4 text-sm text-slate-600 dark:text-slate-300">
        {step === 0 && (
          <>
            <div className="flex items-start gap-3">
              <span className="rounded-lg bg-emerald-50 p-2.5 text-emerald-600 dark:bg-emerald-500/10 dark:text-emerald-300"><Rocket size={22} /></span>
              <div>
                <p className="font-medium text-slate-900 dark:text-white">¡Bienvenido! Configuremos PhishiGuard (solo la primera vez)</p>
                <p className="mt-1">
                  Para que cualquier persona pueda conectar su Gmail con un solo botón, Google exige registrar la aplicación
                  una vez. Le guiaremos paso a paso: son unos 10 minutos y es gratuito.
                </p>
              </div>
            </div>
            <ul className="grid gap-2 sm:grid-cols-2">
              <li className="rounded-lg bg-slate-50 p-3 text-xs dark:bg-slate-950/40"><strong>Usted hará:</strong> crear un proyecto en Google Cloud y copiar dos datos.</li>
              <li className="rounded-lg bg-slate-50 p-3 text-xs dark:bg-slate-950/40"><strong>Después, los usuarios:</strong> solo pulsarán «Continuar con Google».</li>
            </ul>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Los análisis manuales de correos funcionan sin esta configuración; solo es necesaria para revisar y enviar correos de Gmail.
            </p>
            <button type="button" className="text-xs font-medium text-emerald-600 hover:underline dark:text-emerald-400" onClick={() => setStep(CREDENTIALS_STEP)}>
              Ya tengo el ID y el secreto del cliente → ir directamente a pegarlos
            </button>
          </>
        )}

        {step === 1 && (
          <>
            <p className="font-medium text-slate-900 dark:text-white">Cree un proyecto en Google Cloud</p>
            <Steps items={[
              'Pulse el botón de abajo e inicie sesión con su cuenta de Google si se lo pide (acepte las condiciones la primera vez).',
              <>En «Nombre del proyecto» escriba <strong>PhishiGuard</strong> y pulse <strong>Crear</strong>.</>,
              'Espere unos segundos a que aparezca la notificación de proyecto creado y selecciónelo.',
            ]} />
            <CopyValue label="Nombre" value="PhishiGuard" />
            <OpenButton href="https://console.cloud.google.com/projectcreate">Abrir «Crear proyecto»</OpenButton>
          </>
        )}

        {step === 2 && (
          <>
            <p className="font-medium text-slate-900 dark:text-white">Active la Gmail API</p>
            <Steps items={[
              'Pulse el botón de abajo. Compruebe arriba a la izquierda que esté seleccionado el proyecto PhishiGuard.',
              <>Pulse el botón azul <strong>Habilitar</strong>. Si dice «Administrar», ya está activada.</>,
            ]} />
            <OpenButton href="https://console.cloud.google.com/apis/library/gmail.googleapis.com">Abrir Gmail API</OpenButton>
          </>
        )}

        {step === 3 && (
          <>
            <p className="font-medium text-slate-900 dark:text-white">Configure la pantalla de consentimiento</p>
            <p>Es la ventana que verán los usuarios al pulsar «Continuar con Google».</p>
            <Steps items={[
              <>Pulse el botón de abajo y después <strong>Comenzar</strong>.</>,
              <><strong>Nombre de la app:</strong> PhishiGuard. <strong>Correo de asistencia:</strong> el suyo. Pulse <strong>Siguiente</strong>.</>,
              <><strong>Público:</strong> elija <strong>Externo</strong> y pulse <strong>Siguiente</strong>.</>,
              <><strong>Información de contacto:</strong> su correo. Acepte la política y pulse <strong>Crear</strong>.</>,
            ]} />
            <CopyValue label="Nombre de la app" value="PhishiGuard" />
            <OpenButton href="https://console.cloud.google.com/auth/overview">Abrir pantalla de consentimiento</OpenButton>
          </>
        )}

        {step === 4 && (
          <>
            <p className="font-medium text-slate-900 dark:text-white">Permita que cualquiera vincule su Gmail con un clic</p>
            <Steps items={[
              'Pulse el botón de abajo (sección «Público»).',
              <>En <strong>Estado de publicación</strong> pulse <strong>Publicar app</strong> y después <strong>Confirmar</strong>.</>,
            ]} />
            <OpenButton href="https://console.cloud.google.com/auth/audience">Abrir «Público»</OpenButton>
            <Alert tone="info" icon={CircleAlert}>
              Así nadie tiene que estar en una lista y el permiso no caduca cada 7 días. Como la app no está verificada por
              Google, cada persona verá una advertencia («Google no verificó esta app»: pulsar <em>Configuración avanzada →
              Ir a PhishiGuard</em>) y el límite es de 100 personas en total. Si prefiere dejarla en prueba, agregue cada Gmail
              en <strong>Usuarios de prueba → Add users</strong>.
            </Alert>
          </>
        )}

        {step === 5 && (
          <>
            <p className="font-medium text-slate-900 dark:text-white">Cree el cliente (las llaves de PhishiGuard)</p>
            <Steps items={[
              'Pulse el botón de abajo.',
              <><strong>Tipo de aplicación:</strong> Aplicación web. <strong>Nombre:</strong> PhishiGuard.</>,
              <>En <strong>URI de redireccionamiento autorizados</strong> pulse <strong>Agregar URI</strong> y pegue exactamente este valor:</>,
              <>Pulse <strong>Crear</strong>. Google mostrará el <strong>ID de cliente</strong> y el <strong>Secreto del cliente</strong>: déjelos a la vista (o descargue el JSON) para el siguiente paso.</>,
            ]} />
            <CopyValue label="URI" value={redirectUri} />
            <OpenButton href="https://console.cloud.google.com/auth/clients/create">Abrir «Crear cliente»</OpenButton>
          </>
        )}

        {step === CREDENTIALS_STEP && (
          <form id="setup-credentials" onSubmit={save} noValidate className="space-y-4">
            <p className="font-medium text-slate-900 dark:text-white">Pegue el ID y el secreto del cliente</p>
            <p>PhishiGuard los comprobará con Google antes de guardarlos. El secreto se guarda cifrado en el servidor.</p>
            <div>
              <label htmlFor="google-client-id" className="mb-1 block font-medium text-slate-700 dark:text-slate-200">ID de cliente</label>
              <input id="google-client-id" className="field font-mono text-xs" placeholder="123456789-abc...apps.googleusercontent.com"
                value={clientId} onChange={(e) => setClientId(e.target.value)} autoComplete="off" maxLength={200} />
            </div>
            <div>
              <label htmlFor="google-client-secret" className="mb-1 block font-medium text-slate-700 dark:text-slate-200">Secreto del cliente</label>
              <div className="relative">
                <input id="google-client-secret" type={showSecret ? 'text' : 'password'} className="field pr-10 font-mono text-xs"
                  placeholder="GOCSPX-..." value={clientSecret} onChange={(e) => setClientSecret(e.target.value)} autoComplete="off" maxLength={200} />
                <button type="button" onClick={() => setShowSecret((v) => !v)}
                  className="absolute inset-y-0 right-0 flex items-center px-3 text-slate-400 hover:text-slate-600"
                  aria-label={showSecret ? 'Ocultar secreto' : 'Mostrar secreto'}>
                  {showSecret ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>
            {status?.google_configured && status.source === 'interfaz' && (
              <p className="text-xs text-slate-500 dark:text-slate-400">Credenciales actuales: {status.client_id}. Si guarda unas nuevas, reemplazarán a las anteriores.</p>
            )}
          </form>
        )}

        {isLast && (
          <>
            <div className="flex items-center gap-3 rounded-xl bg-emerald-50 p-4 text-emerald-800 ring-1 ring-emerald-600/20 ring-inset dark:bg-emerald-500/10 dark:text-emerald-200">
              <CircleCheck size={28} />
              <div>
                <p className="font-semibold">¡Configuración completada!</p>
                <p className="text-xs opacity-80">Google aceptó las credenciales ({status?.client_id}).</p>
              </div>
            </div>
            <p>Ahora vincule su Gmail. A partir de aquí, cualquier usuario de prueba solo tendrá que pulsar este botón.</p>
            <button type="button" onClick={linkGmail} disabled={redirecting}
              className="inline-flex w-full items-center justify-center gap-3 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-800 shadow-sm transition hover:bg-slate-50 disabled:opacity-60">
              {redirecting ? <LoaderCircle size={18} className="animate-spin" /> : <img alt="" src="/google-g.svg" className="size-5" />}
              {redirecting ? 'Abriendo Google…' : 'Continuar con Google'}
            </button>
          </>
        )}

        {error && <Alert tone="error" icon={CircleAlert}>{error}</Alert>}
      </div>
    </Modal>
  )
}
