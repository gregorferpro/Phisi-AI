import { useEffect, useState } from 'react'
import { Navigate, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { CircleAlert, Eye, EyeOff, LoaderCircle, LogIn, Moon, ShieldCheck, Sun, UserPlus } from 'lucide-react'
import { Alert, SegmentedControl } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { useTheme } from '../hooks/useTheme'
import { api, getErrorMessage } from '../services/api'

function PasswordInput({ id, value, onChange, autoComplete }) {
  const [visible, setVisible] = useState(false)
  return (
    <div className="relative">
      <input id={id} type={visible ? 'text' : 'password'} className="field pr-10" autoComplete={autoComplete}
        value={value} onChange={onChange} maxLength={200} />
      <button type="button" onClick={() => setVisible((v) => !v)}
        className="absolute inset-y-0 right-0 flex items-center px-3 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
        aria-label={visible ? 'Ocultar contraseña' : 'Mostrar contraseña'}>
        {visible ? <EyeOff size={16} /> : <Eye size={16} />}
      </button>
    </div>
  )
}

function Field({ id, label, children }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-200">{label}</label>
      {children}
    </div>
  )
}

export default function LoginPage() {
  const { isAuthenticated, login, register } = useAuth()
  const { resolvedTheme, toggleTheme } = useTheme()
  const navigate = useNavigate()
  const location = useLocation()
  const [searchParams, setSearchParams] = useSearchParams()
  const [mode, setMode] = useState('login')
  const [form, setForm] = useState({ name: '', email: '', password: '', confirm: '' })
  const [loading, setLoading] = useState(null)
  const [error, setError] = useState(null)
  const [googleAvailable, setGoogleAvailable] = useState(false)

  useEffect(() => {
    api.authProviders().then((p) => setGoogleAvailable(p.google)).catch(() => setGoogleAvailable(false))
  }, [])

  useEffect(() => {
    const googleError = searchParams.get('error')
    if (googleError) {
      setError(googleError)
      setSearchParams({}, { replace: true })
    }
  }, [searchParams, setSearchParams])

  const destination = location.state?.from?.pathname || '/'
  if (isAuthenticated) return <Navigate to={destination} replace />

  const update = (field) => (event) => setForm((current) => ({ ...current, [field]: event.target.value }))

  const continueWithGoogle = async () => {
    setLoading('google')
    setError(null)
    try {
      window.location.assign(await api.googleLoginStart())
    } catch (err) {
      setError(getErrorMessage(err))
      setLoading(null)
    }
  }

  const submit = async (event) => {
    event.preventDefault()
    setError(null)
    if (mode === 'login') {
      if (!form.email.trim() || !form.password) return setError('Ingrese su correo y contraseña.')
    } else {
      if (!form.name.trim()) return setError('Escriba su nombre.')
      if (!/^[\w.+-]+@[\w-]+(\.[\w-]+)+$/.test(form.email.trim())) return setError('Escriba un correo válido.')
      if (form.password.length < 8) return setError('La contraseña debe tener al menos 8 caracteres.')
      if (form.password !== form.confirm) return setError('Las contraseñas no coinciden.')
    }
    setLoading('form')
    try {
      if (mode === 'login') await login(form.email.trim(), form.password)
      else await register(form.name.trim(), form.email.trim(), form.password)
      navigate(destination, { replace: true })
    } catch (err) {
      setError(getErrorMessage(err))
      setLoading(null)
    }
  }

  return (
    <div className="flex min-h-full">
      <div className="cyber-bg hidden dark:block" aria-hidden="true" />
      <aside className="hidden w-[44%] flex-col justify-between bg-navy-900 p-12 text-navy-100 lg:flex dark:bg-transparent">
        <div className="flex items-center gap-3">
          <span className="rounded-lg bg-emerald-500/15 p-2 text-emerald-400 dark:bg-transparent dark:p-0 dark:text-lime-400 dark:drop-shadow-[0_0_10px_rgba(163,230,53,0.7)]">
            <ShieldCheck size={30} />
          </span>
          <div>
            <p className="text-lg font-semibold text-white">PhishiGuard</p>
            <p className="text-xs text-navy-300">Detección de phishing con IA</p>
          </div>
        </div>
        <div className="max-w-md">
          <h2 className="text-3xl font-semibold leading-tight tracking-tight text-white">
            Proteja su correo con inteligencia artificial.
          </h2>
          <p className="mt-4 text-sm leading-relaxed text-navy-200">
            Analice correos sospechosos, revise su bandeja de Gmail y compruebe sus mensajes antes de enviarlos.
          </p>
        </div>
        <p className="text-xs text-navy-400">Prototipo académico · Hito 2 · Inteligencia Artificial</p>
      </aside>

      <main className="relative flex flex-1 items-center justify-center p-6">
        <button type="button" onClick={toggleTheme} className="btn-ghost absolute top-4 right-4 p-2" aria-label="Cambiar tema">
          {resolvedTheme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
        </button>

        <div className="animate-fade-in w-full max-w-sm dark:max-w-md dark:rounded-3xl dark:border dark:border-cyan-300/15 dark:bg-slate-900/50 dark:p-8 dark:shadow-[0_0_50px_-20px_rgba(34,211,238,0.5)] dark:backdrop-blur-xl">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <span className="rounded-lg bg-emerald-500/15 p-2 text-emerald-500"><ShieldCheck size={24} /></span>
            <p className="text-lg font-semibold">PhishiGuard</p>
          </div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900 dark:text-white">
            {mode === 'login' ? 'Iniciar sesión' : 'Crear cuenta'}
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            {mode === 'login' ? 'Bienvenido de nuevo a PhishiGuard.' : 'Regístrese gratis en menos de un minuto.'}
          </p>

          {googleAvailable && (
            <>
              <button type="button" onClick={continueWithGoogle} disabled={Boolean(loading)}
                className="mt-6 inline-flex w-full items-center justify-center gap-3 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-800 shadow-sm transition hover:bg-slate-50 disabled:opacity-60 dark:border-cyan-300/20">
                {loading === 'google' ? <LoaderCircle size={18} className="animate-spin" /> : <img alt="" src="/google-g.svg" className="size-5" />}
                {loading === 'google' ? 'Abriendo Google…' : 'Continuar con Google'}
              </button>
              <div className="my-5 flex items-center gap-3 text-xs text-slate-400">
                <span className="h-px flex-1 bg-slate-200 dark:bg-slate-700" /> o con su correo <span className="h-px flex-1 bg-slate-200 dark:bg-slate-700" />
              </div>
            </>
          )}

          <div className={googleAvailable ? '' : 'mt-6'}>
            <SegmentedControl
              value={mode}
              onChange={(value) => { setMode(value); setError(null) }}
              options={[
                { value: 'login', label: 'Iniciar sesión', icon: LogIn },
                { value: 'register', label: 'Crear cuenta', icon: UserPlus },
              ]}
            />
          </div>

          <form onSubmit={submit} noValidate className="mt-5 space-y-4">
            {mode === 'register' && (
              <Field id="name" label="Nombre">
                <input id="name" className="field" autoComplete="name" value={form.name} onChange={update('name')} maxLength={120} />
              </Field>
            )}
            <Field id="email" label={mode === 'login' ? 'Correo (o usuario)' : 'Correo'}>
              <input id="email" className="field" autoComplete={mode === 'login' ? 'username' : 'email'} autoFocus
                value={form.email} onChange={update('email')} maxLength={320} />
            </Field>
            <Field id="password" label="Contraseña">
              <PasswordInput id="password" value={form.password} onChange={update('password')}
                autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />
            </Field>
            {mode === 'register' && (
              <Field id="confirm" label="Repita la contraseña">
                <PasswordInput id="confirm" value={form.confirm} onChange={update('confirm')} autoComplete="new-password" />
              </Field>
            )}

            {error && <Alert tone="error" icon={CircleAlert}>{error}</Alert>}

            <button type="submit" className="btn-primary w-full py-2.5" disabled={Boolean(loading)}>
              {loading === 'form' ? <LoaderCircle size={16} className="animate-spin" /> : mode === 'login' ? <LogIn size={16} /> : <UserPlus size={16} />}
              {loading === 'form' ? 'Un momento…' : mode === 'login' ? 'Ingresar' : 'Crear cuenta'}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-500 dark:text-slate-400">
            {mode === 'login' ? '¿No tiene cuenta? ' : '¿Ya tiene cuenta? '}
            <button type="button" className="font-semibold text-emerald-600 hover:underline dark:text-emerald-400"
              onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError(null) }}>
              {mode === 'login' ? 'Regístrese' : 'Inicie sesión'}
            </button>
          </p>
          <p className="mt-4 text-center text-xs text-slate-400 dark:text-slate-500">
            Administrador: usuario <span className="font-mono">admin</span> (contraseña inicial <span className="font-mono">admin</span>).
          </p>
        </div>
      </main>
    </div>
  )
}
