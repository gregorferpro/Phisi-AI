import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  ChartColumn,
  ChevronDown,
  History,
  LayoutDashboard,
  LogOut,
  Moon,
  ScanSearch,
  Send,
  Settings,
  ShieldCheck,
  Sun,
} from 'lucide-react'
import GmailLinkModal, { GMAIL_PROMPT_DISMISSED_KEY } from '../components/GmailLinkModal'
import SetupWizard, { SETUP_LATER_KEY } from '../components/SetupWizard'
import { SetupWizardContext } from '../hooks/useSetupWizard'
import { useAuth } from '../hooks/useAuth'
import { useTheme } from '../hooks/useTheme'
import { api } from '../services/api'
import { cn } from '../utils/format'

export const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/analizar', label: 'Analizar correo', icon: ScanSearch },
  { to: '/redactar', label: 'Redactar correo', icon: Send },
  { to: '/historial', label: 'Historial', icon: History },
  { to: '/estadisticas', label: 'Estadísticas', icon: ChartColumn },
  { to: '/configuracion', label: 'Configuración', icon: Settings },
]

function Logo() {
  return (
    <div className="flex items-center gap-2.5">
      <ShieldCheck size={30} className="text-lime-400 drop-shadow-[0_0_10px_rgba(163,230,53,0.7)]" />
      <p className="text-xl font-bold tracking-tight text-white">PhishiGuard</p>
    </div>
  )
}

function Sidebar() {
  return (
    <aside className="fixed top-4 bottom-4 left-4 z-40 hidden w-60 flex-col rounded-3xl bg-navy-900 text-navy-100 shadow-xl lg:flex dark:border dark:border-cyan-300/15 dark:bg-slate-900/45 dark:shadow-[0_0_40px_-18px_rgba(34,211,238,0.45)] dark:backdrop-blur-xl">
      <div className="px-6 pt-7 pb-4">
        <Logo />
      </div>
      <nav className="mt-4 flex-1 space-y-1.5 px-3">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-xl px-4 py-2.5 text-sm font-medium transition',
                isActive
                  ? 'bg-cyan-400/15 text-white ring-1 ring-cyan-300/40 shadow-[0_0_24px_-4px_rgba(34,211,238,0.55)]'
                  : 'text-navy-200 hover:bg-white/5 hover:text-white dark:text-slate-300',
              )
            }
          >
            {({ isActive }) => (
              <>
                <Icon size={18} className={isActive ? 'text-cyan-300' : ''} />
                {label}
              </>
            )}
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}

function Dock() {
  return (
    <div className="pointer-events-none fixed inset-x-0 bottom-4 z-30 flex justify-center px-4 lg:left-64">
      <nav className="glass pointer-events-auto flex items-center gap-1 rounded-2xl p-2 shadow-lg">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            title={label}
            aria-label={label}
            className={({ isActive }) =>
              cn(
                'flex size-11 items-center justify-center rounded-xl transition',
                isActive
                  ? 'bg-cyan-500 text-white shadow-[0_0_20px_-2px_rgba(34,211,238,0.8)] dark:bg-cyan-400/90 dark:text-slate-950'
                  : 'text-slate-500 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-cyan-400/10 dark:hover:text-white',
              )
            }
          >
            <Icon size={20} />
          </NavLink>
        ))}
      </nav>
    </div>
  )
}

function GmailLogo({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <path fill="#4caf50" d="M45 16.2l-5 2.75-5 4.75V40h7a3 3 0 0 0 3-3V16.2z" />
      <path fill="#1e88e5" d="M3 16.2l3.61 1.71L13 23.7V40H6a3 3 0 0 1-3-3V16.2z" />
      <path fill="#e53935" d="M35 11.2L24 19.45 13 11.2 12 17l1 6.7 11 8.25 11-8.25 1-6.7z" />
      <path fill="#c62828" d="M3 12.3v3.9l10 7.5V11.2L9.88 8.86A4.23 4.23 0 0 0 3 12.3z" />
      <path fill="#fbc02d" d="M45 12.3v3.9l-10 7.5V11.2l3.12-2.34A4.23 4.23 0 0 1 45 12.3z" />
    </svg>
  )
}

function GmailPill() {
  const [status, setStatus] = useState(null)
  const location = useLocation()

  useEffect(() => {
    api.mailboxStatus().then(setStatus).catch(() => setStatus(null))
  }, [location.pathname])

  if (!status?.google_configured) return null
  const ok = status.linked && !status.needs_reauth
  const label = ok ? 'Gmail conectado' : status.linked ? 'Reconectar Gmail' : 'Vincular Gmail'
  return (
    <Link
      to="/configuracion"
      title={status.user ?? label}
      className="glass hidden items-center gap-2 rounded-full px-3.5 py-2 text-sm font-medium text-slate-700 transition hover:border-cyan-300/40 sm:inline-flex dark:text-slate-100"
    >
      <GmailLogo />
      {label}
      {!ok && <span className="size-2 rounded-full bg-amber-400" />}
      <ChevronDown size={15} className="text-slate-400" />
    </Link>
  )
}

function initials(name) {
  const parts = (name ?? '').trim().split(/\s+/).filter(Boolean)
  if (!parts.length) return '?'
  return (parts[0][0] + (parts[1]?.[0] ?? '')).toUpperCase()
}

function UserMenu() {
  const { user, username, logout } = useAuth()
  const { resolvedTheme, toggleTheme } = useTheme()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const ref = useRef(null)

  useEffect(() => {
    if (!open) return undefined
    const onClick = (event) => ref.current && !ref.current.contains(event.target) && setOpen(false)
    const onKey = (event) => event.key === 'Escape' && setOpen(false)
    document.addEventListener('mousedown', onClick)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onClick)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex size-11 items-center justify-center rounded-full bg-lime-400 text-sm font-bold text-slate-950 shadow-[0_0_20px_-4px_rgba(163,230,53,0.7)] transition hover:bg-lime-300"
        aria-label="Menú de usuario"
        aria-expanded={open}
      >
        {initials(username)}
      </button>
      {open && (
        <div className="glass animate-fade-in absolute right-0 z-50 mt-2 w-64 rounded-2xl p-2 dark:bg-[#08121f]/95">
          <div className="px-3 py-2">
            <p className="truncate text-sm font-semibold text-slate-900 dark:text-white">{username}</p>
            <p className="truncate text-xs text-slate-500 dark:text-slate-400">{user?.email}</p>
          </div>
          <div className="my-1 border-t border-slate-100 dark:border-cyan-300/10" />
          <button type="button" className="btn-ghost w-full justify-start" onClick={toggleTheme}>
            {resolvedTheme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
            {resolvedTheme === 'dark' ? 'Modo claro' : 'Modo oscuro'}
          </button>
          <button
            type="button"
            className="btn-ghost w-full justify-start text-rose-600 dark:text-rose-300"
            onClick={() => {
              logout()
              navigate('/login', { replace: true })
            }}
          >
            <LogOut size={16} /> Cerrar sesión
          </button>
        </div>
      )}
    </div>
  )
}

export default function AppLayout() {
  const [gmailModal, setGmailModal] = useState(null)
  const [setup, setSetup] = useState({ open: false, step: 0 })
  const [setupVersion, setSetupVersion] = useState(0)
  const { justLoggedIn, clearJustLoggedIn, isAdmin, username } = useAuth()

  // Primera vez (Google sin configurar): al administrador se le abre la configuración inicial, salvo que la
  // haya pospuesto en esta sesión del navegador.
  useEffect(() => {
    if (!isAdmin) return
    api
      .setupStatus()
      .then((setupStatus) => {
        if (!setupStatus.google_configured && sessionStorage.getItem(SETUP_LATER_KEY) !== '1') {
          setSetup({ open: true, step: 0 })
        }
      })
      .catch(() => {})
  }, [isAdmin])

  // Tras iniciar sesión, si Google ya está configurado, se ofrece vincular (o reconectar) Gmail con un clic.
  useEffect(() => {
    if (!justLoggedIn) return
    clearJustLoggedIn()
    api
      .setupStatus()
      .then((setupStatus) => {
        if (!setupStatus.google_configured) return null
        return api.mailboxStatus().then((status) => {
          if (status.linked && status.needs_reauth) setGmailModal({ reconnect: true })
          else if (!status.linked && localStorage.getItem(GMAIL_PROMPT_DISMISSED_KEY) !== '1') setGmailModal({ reconnect: false })
        })
      })
      .catch(() => {})
  }, [justLoggedIn, clearJustLoggedIn])

  const setupContext = useMemo(
    () => ({ openSetup: (step = 0) => setSetup({ open: true, step }), setupVersion }),
    [setupVersion],
  )

  const firstName = (username ?? '').trim().split(/\s+/)[0]

  return (
    <SetupWizardContext.Provider value={setupContext}>
      <div className="min-h-full">
        <div className="cyber-bg hidden dark:block" aria-hidden="true" />
        <Sidebar />
        <div className="lg:pl-64">
          <header className="flex h-20 items-center justify-between gap-4 px-4 sm:px-8">
            <div className="flex items-center gap-4">
              <span className="lg:hidden">
                <Logo />
              </span>
              <p className="hidden border-l-2 border-cyan-300/40 pl-4 text-lg text-slate-700 sm:block lg:border-l-0 lg:pl-0 dark:text-slate-200">
                Bienvenido, <span className="font-semibold text-slate-900 dark:text-white">{firstName}</span>
              </p>
            </div>
            <div className="flex items-center gap-3">
              <GmailPill />
              <UserMenu />
            </div>
          </header>
          <main className="mx-auto max-w-7xl px-4 pt-2 pb-28 sm:px-8">
            <Outlet />
          </main>
        </div>
        <Dock />
        <GmailLinkModal open={Boolean(gmailModal)} reconnect={gmailModal?.reconnect} onClose={() => setGmailModal(null)} />
        <SetupWizard
          open={setup.open}
          initialStep={setup.step}
          onClose={() => setSetup({ open: false, step: 0 })}
          onConfigured={() => setSetupVersion((v) => v + 1)}
        />
      </div>
    </SetupWizardContext.Provider>
  )
}
