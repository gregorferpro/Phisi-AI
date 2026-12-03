import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { CircleAlert, CircleCheck, Inbox, LoaderCircle, RefreshCw, Rocket, Unlink } from 'lucide-react'
import ConnectGmailButton from './ConnectGmailButton'
import { useAsync } from '../hooks/useAsync'
import { useAutoRefresh } from '../hooks/useAutoRefresh'
import { useAuth } from '../hooks/useAuth'
import { useSetupWizard } from '../hooks/useSetupWizard'
import { CREDENTIALS_STEP } from './SetupWizard'
import { api, getErrorMessage } from '../services/api'
import { formatDateTime } from '../utils/format'
import GmailLinkModal from './GmailLinkModal'
import { Alert, Card, ErrorState, Loading, Modal } from './ui'

function SyncSummary({ result }) {
  const items = [
    ['Revisados', result.fetched],
    ['Analizados', result.analyzed],
    ['Ya analizados u omitidos', result.skipped],
    ['Phishing', result.phishing],
    ['Etiquetados', result.labeled],
    ['Poco fiables (otro idioma, sin etiquetar)', result.unreliable ?? 0],
  ]
  return (
    <div className="mt-4 rounded-lg border border-slate-200 p-3 text-sm dark:border-cyan-300/15">
      <p className="mb-2 text-xs text-slate-500 dark:text-slate-400">Última sincronización: {formatDateTime(result.finished_at)}</p>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
        {items.map(([label, value]) => (
          <div key={label}>
            <p className="text-lg font-semibold tabular-nums text-slate-900 dark:text-white">{value}</p>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">{label}</p>
          </div>
        ))}
      </div>
      {result.errors.length > 0 && (
        <ul className="mt-2 list-disc pl-5 text-xs text-amber-700 dark:text-amber-300">
          {result.errors.map((error) => <li key={error}>{error}</li>)}
        </ul>
      )}
    </div>
  )
}

export default function MailboxCard() {
  const { setupVersion, openSetup } = useSetupWizard()
  const { isAdmin } = useAuth()
  const { data, error, loading, reload } = useAsync(() => api.mailboxStatus(), [setupVersion])
  useAutoRefresh(reload)
  const [searchParams, setSearchParams] = useSearchParams()
  const [modal, setModal] = useState(null) // { mode, reason }
  const [confirmUnlink, setConfirmUnlink] = useState(false)
  const [busy, setBusy] = useState(null)
  const [actionError, setActionError] = useState(null)
  const [lastResult, setLastResult] = useState(null)

  // Al volver de Google: /configuracion?gmail=vinculado  o  ?gmail=error&motivo=...
  useEffect(() => {
    const result = searchParams.get('gmail')
    if (!result) return
    if (result.startsWith('vinculado')) setModal({ mode: 'linked', withoutSend: result === 'vinculado_sin_envio' })
    else setModal({ mode: 'error', reason: searchParams.get('motivo') })
    setSearchParams({}, { replace: true })
    reload()
  }, [searchParams, setSearchParams, reload])

  const sync = async () => {
    setBusy('sync')
    setActionError(null)
    try {
      setLastResult(await api.mailboxSync())
      reload()
    } catch (err) {
      setActionError(getErrorMessage(err))
      reload()
    } finally {
      setBusy(null)
    }
  }

  const unlink = async () => {
    setBusy('unlink')
    setActionError(null)
    try {
      await api.unlinkMailbox()
      setLastResult(null)
      setConfirmUnlink(false)
      reload()
    } catch (err) {
      setActionError(getErrorMessage(err))
    } finally {
      setBusy(null)
    }
  }

  const result = lastResult ?? data?.last_sync

  return (
    <Card
      className="lg:col-span-2"
      title="Gmail vinculado"
      description="PhishiGuard revisa los correos recientes de su bandeja, los analiza con el modelo y etiqueta los sospechosos. No borra, no mueve y no marca como leído ningún correo."
      icon={Inbox}
    >
      {loading && !data && <Loading />}
      {error && <ErrorState message={getErrorMessage(error)} onRetry={reload} />}

      {data && !data.linked && (
        <div className="flex flex-wrap items-center justify-between gap-3 text-sm text-slate-600 dark:text-slate-300">
          <p>
            {data.google_configured
              ? 'Todavía no hay una cuenta de Gmail vinculada.'
              : 'Primero hay que hacer la configuración inicial con Google (solo una vez).'}
          </p>
          {data.google_configured ? (
            <ConnectGmailButton className="w-full sm:w-80" />
          ) : isAdmin ? (
            <button type="button" className="btn-primary" onClick={() => openSetup()}>
              <Rocket size={15} /> Configuración inicial
            </button>
          ) : (
            <span className="text-xs text-slate-500 dark:text-slate-400">Pida al administrador que la complete.</span>
          )}
        </div>
      )}
      {data?.google_configured && isAdmin && (
        <p className="mt-4 flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-slate-100 pt-3 text-xs text-slate-500 dark:border-cyan-300/10 dark:text-slate-400">
          Conexión con Google configurada.
          <button type="button" className="font-medium text-emerald-600 hover:underline dark:text-emerald-400" onClick={() => openSetup(CREDENTIALS_STEP)}>
            Cambiar credenciales de Google
          </button>
          <button type="button" className="font-medium text-emerald-600 hover:underline dark:text-emerald-400" onClick={() => openSetup(0)}>
            Ver la guía de configuración
          </button>
        </p>
      )}

      {data && data.linked && (
        <>
          {data.needs_reauth && (
            <Alert tone="warning" icon={CircleAlert} className="mb-4">
              <p className="mb-2">Google pidió confirmar de nuevo el permiso.</p>
              <ConnectGmailButton label="Volver a conectar" className="max-w-xs" showHint={false} />
            </Alert>
          )}
          <div className="flex flex-wrap items-start justify-between gap-4">
            <dl className="grid gap-x-8 gap-y-1 text-sm sm:grid-cols-2">
              <div><dt className="inline text-slate-500 dark:text-slate-400">Cuenta: </dt><dd className="inline font-medium">{data.user}</dd></div>
              <div><dt className="inline text-slate-500 dark:text-slate-400">Etiqueta: </dt><dd className="inline font-medium">{data.apply_label ? data.label : 'desactivada'}</dd></div>
              <div><dt className="inline text-slate-500 dark:text-slate-400">Alcance: </dt><dd className="inline font-medium">últimos {data.lookback_days} días · máx. {data.max_messages} correos</dd></div>
              <div><dt className="inline text-slate-500 dark:text-slate-400">Automático: </dt><dd className="inline font-medium">{data.auto_sync_minutes ? `cada ${data.auto_sync_minutes} min` : 'desactivado'}</dd></div>
            </dl>
            <div className="flex flex-wrap gap-2">
              <button type="button" className="btn-primary" onClick={sync} disabled={Boolean(busy)}>
                {busy === 'sync' ? <LoaderCircle size={15} className="animate-spin" /> : <RefreshCw size={15} />}
                {busy === 'sync' ? 'Analizando…' : 'Analizar bandeja ahora'}
              </button>
              <Link to="/historial" className="btn-secondary">Ver historial</Link>
              <button type="button" className="btn-secondary hover:text-rose-600" onClick={() => setConfirmUnlink(true)} disabled={Boolean(busy)}>
                <Unlink size={15} /> Desvincular
              </button>
            </div>
          </div>
          {actionError && <Alert tone="error" icon={CircleAlert} className="mt-4">{actionError}</Alert>}
          {!actionError && data.last_error && !lastResult && (
            <Alert tone="warning" icon={CircleAlert} className="mt-4">Último error: {data.last_error}</Alert>
          )}
          {result && <SyncSummary result={result} />}
          {result && !actionError && (
            <p className="mt-3 flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
              <CircleCheck size={13} /> Los resultados son predicciones del modelo, entrenado con correos en inglés; revise los correos etiquetados antes de actuar.
            </p>
          )}
        </>
      )}

      <GmailLinkModal
        open={Boolean(modal)}
        mode={modal?.mode}
        errorReason={modal?.reason}
        reconnect={modal?.reconnect}
        withoutSend={modal?.withoutSend}
        onClose={() => {
          setModal(null)
          reload()
        }}
      />
      <Modal
        open={confirmUnlink}
        onClose={() => setConfirmUnlink(false)}
        title="Desvincular Gmail"
        footer={
          <>
            <button type="button" className="btn-secondary" onClick={() => setConfirmUnlink(false)}>Cancelar</button>
            <button type="button" className="btn-danger" onClick={unlink} disabled={busy === 'unlink'}>
              {busy === 'unlink' ? 'Desvinculando…' : 'Desvincular'}
            </button>
          </>
        }
      >
        <p className="text-sm text-slate-600 dark:text-slate-300">
          PhishiGuard dejará de revisar su Gmail y se revocará el permiso en Google. Los análisis ya realizados se
          conservan en el historial y las etiquetas puestas en Gmail no se modifican.
        </p>
      </Modal>
    </Card>
  )
}
