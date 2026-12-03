import { useEffect, useState } from 'react'
import { CircleAlert, CircleCheck, Inbox, LoaderCircle, RefreshCw, ShieldCheck } from 'lucide-react'
import { useAuth } from '../hooks/useAuth'
import { useSetupWizard } from '../hooks/useSetupWizard'
import { api, getErrorMessage } from '../services/api'
import ConnectGmailButton from './ConnectGmailButton'
import { Alert, Modal } from './ui'

export const GMAIL_PROMPT_DISMISSED_KEY = 'phishiguard-gmail-prompt-dismissed'

/**
 * Vinculación de Gmail con un clic.
 * mode: 'intro' (botón «Vincular Gmail»), 'linked' (vuelta de Google con éxito) o 'error' (vuelta con error).
 */
export default function GmailLinkModal({ open, onClose, mode = 'intro', errorReason, reconnect = false, withoutSend = false }) {
  const { openSetup } = useSetupWizard()
  const { isAdmin } = useAuth()
  const [error, setError] = useState(null)
  const [dontShowAgain, setDontShowAgain] = useState(false)
  const [syncing, setSyncing] = useState(false)
  const [syncResult, setSyncResult] = useState(null)
  const [status, setStatus] = useState(null)

  useEffect(() => {
    if (!open) return
    setError(null)
    setSyncResult(null)
    api.mailboxStatus().then(setStatus).catch(() => setStatus(null))
  }, [open])

  const close = () => {
    if (dontShowAgain) localStorage.setItem(GMAIL_PROMPT_DISMISSED_KEY, '1')
    onClose()
  }

  const syncNow = async () => {
    setSyncing(true)
    setError(null)
    try {
      setSyncResult(await api.mailboxSync())
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSyncing(false)
    }
  }

  const notConfigured = status && !status.google_configured

  const footer =
    mode === 'linked' ? (
      <button type="button" className="btn-primary" onClick={close}>Finalizar</button>
    ) : (
      <div className="flex w-full flex-wrap items-center justify-between gap-2">
        {mode === 'intro' && !reconnect ? (
          <label className="inline-flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
            <input type="checkbox" className="size-4 accent-emerald-600" checked={dontShowAgain} onChange={(e) => setDontShowAgain(e.target.checked)} />
            No volver a mostrar al iniciar sesión
          </label>
        ) : <span />}
        <button type="button" className="btn-secondary" onClick={close}>
          {mode === 'error' ? 'Cerrar' : 'Ahora no'}
        </button>
      </div>
    )

  return (
    <Modal open={open} onClose={close} title={reconnect ? 'Volver a conectar Gmail' : 'Vincular su cuenta de Gmail'} footer={footer}>
      {mode === 'intro' && (
        <div className="space-y-5 text-sm text-slate-600 dark:text-slate-300">
          <div className="flex flex-col items-center text-center">
            <span className="rounded-full bg-emerald-50 p-3 text-emerald-600 dark:bg-emerald-500/10 dark:text-emerald-300"><Inbox size={26} /></span>
            <p className="mt-3 text-base font-semibold text-slate-900 dark:text-white">
              {reconnect ? 'Vuelva a conectar su Gmail' : 'Proteja su bandeja de Gmail'}
            </p>
            <p className="mt-1 max-w-sm">
              {reconnect
                ? 'Google pidió confirmar de nuevo el permiso. Es un solo clic.'
                : 'Un clic y PhishiGuard revisará sus correos con IA y marcará los sospechosos.'}
            </p>
          </div>

          {notConfigured ? (
            <div className="space-y-3">
              <Alert tone="warning" icon={CircleAlert}>
                {isAdmin
                  ? 'Antes de vincular Gmail hay que hacer la configuración inicial con Google (solo una vez).'
                  : 'El administrador aún no completó la configuración con Google.'}
              </Alert>
              {isAdmin && (
                <button type="button" className="btn-primary w-full" onClick={() => { onClose(); openSetup() }}>
                  Abrir la configuración inicial
                </button>
              )}
            </div>
          ) : (
            <>
              <ConnectGmailButton label={reconnect ? 'Volver a conectar' : 'Vincular Gmail'} />
              <p className="flex items-start gap-1.5 rounded-lg bg-slate-50 p-2.5 text-[11px] leading-relaxed text-slate-500 dark:bg-slate-950/40 dark:text-slate-400">
                <ShieldCheck size={13} className="mt-0.5 shrink-0 text-emerald-600" />
                <span>
                  PhishiGuard nunca ve su contraseña, no borra correos y solo envía los que usted confirme. Si Google muestra
                  «Google no verificó esta app», pulse <strong>Continuar</strong> (o <strong>Configuración avanzada → Ir a PhishiGuard</strong>).
                </span>
              </p>
            </>
          )}
          {error && <Alert tone="error" icon={CircleAlert}>{error}</Alert>}
        </div>
      )}

      {mode === 'error' && (
        <div className="space-y-4 text-sm text-slate-600 dark:text-slate-300">
          <Alert tone="error" icon={CircleAlert}>
            <p className="font-medium">No se pudo vincular la cuenta</p>
            <p className="mt-1">{errorReason || 'Se produjo un error al conectar con Google.'}</p>
          </Alert>
          <ConnectGmailButton label="Intentar de nuevo" />
          {error && <Alert tone="error" icon={CircleAlert}>{error}</Alert>}
        </div>
      )}

      {mode === 'linked' && !status && <p className="py-6 text-center text-sm text-slate-500">Comprobando la cuenta…</p>}
      {mode === 'linked' && status && !status.linked && (
        <Alert tone="error" icon={CircleAlert}>No se encontró ninguna cuenta vinculada. Vuelva a pulsar «Vincular Gmail».</Alert>
      )}
      {mode === 'linked' && status?.linked && (
        <div className="space-y-4 text-sm text-slate-600 dark:text-slate-300">
          <div className="flex items-center gap-3 rounded-xl bg-emerald-50 p-4 text-emerald-800 ring-1 ring-emerald-600/20 ring-inset dark:bg-emerald-500/10 dark:text-emerald-200">
            <CircleCheck size={28} />
            <div>
              <p className="font-semibold">¡Gmail vinculado{status?.user ? `: ${status.user}` : ''}!</p>
              <p className="text-xs opacity-80">PhishiGuard ya puede revisar su bandeja de entrada.</p>
            </div>
          </div>
          <button type="button" className="btn-primary w-full" onClick={syncNow} disabled={syncing}>
            {syncing ? <LoaderCircle size={15} className="animate-spin" /> : <RefreshCw size={15} />}
            {syncing ? 'Analizando su bandeja…' : 'Analizar mi bandeja ahora'}
          </button>
          {syncResult && (
            <Alert tone="info" icon={CircleCheck}>
              Se revisaron {syncResult.fetched} correos: {syncResult.analyzed} analizados y {syncResult.labeled} recibieron la
              etiqueta en Gmail. {syncResult.unreliable ? `${syncResult.unreliable} están en otro idioma: su resultado es poco fiable y no se etiquetaron.` : ''}
            </Alert>
          )}
          {error && <Alert tone="error" icon={CircleAlert}>{error}</Alert>}
          {withoutSend && (
            <Alert tone="warning" icon={CircleAlert}>
              No se concedió el permiso de envío: podrá analizar su bandeja, pero no enviar correos desde PhishiGuard.
              Para activarlo, vuelva a vincular y marque la casilla de envío.
            </Alert>
          )}
          <p className="text-xs text-slate-500 dark:text-slate-400">
            El modelo se entrenó con correos en inglés: revise los correos etiquetados antes de actuar.
          </p>
        </div>
      )}
    </Modal>
  )
}
