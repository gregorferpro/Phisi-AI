import { useState } from 'react'
import { CircleAlert, CircleCheck, Eraser, LoaderCircle, Rocket, ScanSearch, Send, ShieldAlert, ShieldCheck, TriangleAlert } from 'lucide-react'
import ConnectGmailButton from '../components/ConnectGmailButton'
import ExplanationPanel from '../components/ExplanationPanel'
import ProbabilityMeter from '../components/ProbabilityMeter'
import { Alert, Card, EmptyState, ErrorState, Loading, PageHeader, ResultBadge, RiskBadge } from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { useAuth } from '../hooks/useAuth'
import { useAutoRefresh } from '../hooks/useAutoRefresh'
import SentSuccessModal from '../components/SentSuccessModal'
import { useSetupWizard } from '../hooks/useSetupWizard'
import { api, getErrorMessage } from '../services/api'
import { cn, formatDateTime, formatPercent, truncate } from '../utils/format'

const EMPTY = { to: '', cc: '', subject: '', body: '' }
const ADDRESS = /^[\w.+-]+@[\w-]+(\.[\w-]+)+$/
// Separa por comas o punto y coma y quita repetidos (sin distinguir mayúsculas)
const splitAddresses = (value, exclude = []) => {
  const seen = new Set(exclude.map((item) => item.toLowerCase()))
  return value.split(/[,;]/).map((item) => item.trim()).filter((item) => {
    if (!item || seen.has(item.toLowerCase())) return false
    seen.add(item.toLowerCase())
    return true
  })
}

function validate(form) {
  const errors = {}
  const to = splitAddresses(form.to)
  if (!to.length) errors.to = 'Indique al menos un destinatario.'
  const bad = [...to, ...splitAddresses(form.cc)].find((address) => !ADDRESS.test(address))
  if (bad) errors[to.includes(bad) ? 'to' : 'cc'] = `«${bad}» no es una dirección válida.`
  if (/[\r\n]/.test(form.subject)) errors.subject = 'El asunto no puede tener saltos de línea.'
  if (!form.body.trim()) errors.body = 'Escriba el mensaje.'
  return errors
}

function CheckResult({ check }) {
  const phishing = check.result === 'phishing'
  const Icon = phishing ? ShieldAlert : ShieldCheck
  return (
    <div className="animate-fade-in space-y-4">
      <div className={cn(
        'flex items-center gap-3 rounded-xl p-4 ring-1 ring-inset',
        phishing
          ? 'bg-rose-50 text-rose-700 ring-rose-600/20 dark:bg-rose-500/10 dark:text-rose-300'
          : 'bg-emerald-50 text-emerald-700 ring-emerald-600/20 dark:bg-emerald-500/10 dark:text-emerald-300',
      )}>
        <Icon size={32} strokeWidth={1.6} />
        <div>
          <p className="text-xs font-medium uppercase tracking-wider opacity-80">Revisión antes de enviar</p>
          <p className="text-lg font-bold">
            {phishing ? 'Parece phishing' : 'No parece phishing'}
            {check.reliable === false && <span className="ml-2 text-xs font-medium opacity-80">(poco fiable)</span>}
          </p>
        </div>
        <div className="ml-auto"><RiskBadge level={check.risk_level} /></div>
      </div>
      <ProbabilityMeter probability={check.phishing_probability} riskLevel={check.risk_level} />
      <ExplanationPanel explanation={check.explanation} />
    </div>
  )
}

export default function ComposePage() {
  const { openSetup, setupVersion } = useSetupWizard()
  const { isAdmin } = useAuth()
  const status = useAsync(() => api.mailboxStatus(), [setupVersion])
  const sent = useAsync(() => api.composeSent(), [])
  useAutoRefresh(sent.reload)
  const [form, setForm] = useState(EMPTY)
  const [errors, setErrors] = useState({})
  const [check, setCheck] = useState(null)
  const [checkedKey, setCheckedKey] = useState(null)
  const [acknowledge, setAcknowledge] = useState(false)
  const [busy, setBusy] = useState(null)
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(null)

  const contentKey = `${form.subject}\u0000${form.body}`
  const checkIsCurrent = check && checkedKey === contentKey

  const update = (field) => (event) => {
    setForm((current) => ({ ...current, [field]: event.target.value }))
    setErrors((current) => ({ ...current, [field]: undefined }))
    setSuccess(null)
  }

  const runCheck = async () => {
    const validation = validate(form)
    setErrors(validation)
    if (Object.keys(validation).length) return
    setBusy('check')
    setError(null)
    try {
      setCheck(await api.composeCheck(form.subject, form.body))
      setCheckedKey(contentKey)
      setAcknowledge(false)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setBusy(null)
    }
  }

  const send = async () => {
    setBusy('send')
    setError(null)
    try {
      const to = splitAddresses(form.to)
      const cc = splitAddresses(form.cc, to)
      const result = await api.composeSend({ to, cc, subject: form.subject, body: form.body, acknowledge_risk: acknowledge })
      setSuccess({ ...result, to, cc })
      setForm(EMPTY)
      setCheck(null)
      setCheckedKey(null)
      setAcknowledge(false)
      sent.reload()
    } catch (err) {
      if (err.response?.status === 409) {
        setCheck(err.response.data.check)
        setCheckedKey(contentKey)
      }
      setError(getErrorMessage(err))
    } finally {
      setBusy(null)
    }
  }

  const clear = () => {
    setForm(EMPTY)
    setErrors({})
    setCheck(null)
    setCheckedKey(null)
    setError(null)
    setSuccess(null)
  }

  const header = (
    <PageHeader
      title="Redactar correo"
      description="Escriba un correo y envíelo con su Gmail vinculado. Antes de enviarlo, el modelo de IA lo revisa y le avisa si parece phishing."
    />
  )

  if (status.loading && !status.data) return <>{header}<Loading /></>
  if (status.error) return <>{header}<Card><ErrorState message={getErrorMessage(status.error)} onRetry={status.reload} /></Card></>

  const mailbox = status.data
  if (!mailbox.google_configured || !mailbox.linked || !mailbox.can_send) {
    const notConfigured = !mailbox.google_configured
    return (
      <>
        {header}
        <Card>
          <EmptyState
            icon={Send}
            title={notConfigured ? 'Falta la configuración inicial' : !mailbox.linked ? 'Vincule su Gmail para enviar correos' : 'Falta el permiso de envío'}
            description={
              notConfigured
                ? isAdmin
                  ? 'Primero hay que registrar PhishiGuard en Google (solo una vez). El asistente le guía paso a paso.'
                  : 'El administrador aún no completó la configuración con Google.'
                : !mailbox.linked
                  ? 'Pulse el botón y elija su cuenta de Google. PhishiGuard nunca ve su contraseña.'
                  : 'Su Gmail se vinculó sin permiso para enviar. Vuelva a conectar y marque la casilla de envío en la ventana de Google.'
            }
            action={
              notConfigured ? (
                isAdmin ? <button type="button" className="btn-primary" onClick={() => openSetup()}><Rocket size={15} /> Configuración inicial</button> : null
              ) : (
                <ConnectGmailButton className="w-80 max-w-full" label={mailbox.linked ? 'Volver a conectar' : 'Vincular Gmail'} />
              )
            }
          />
        </Card>
      </>
    )
  }

  // Solo se exige confirmación si el resultado es fiable (correo en inglés); en otros idiomas solo se avisa.
  const phishing = checkIsCurrent && check.requires_confirmation
  const canSend = checkIsCurrent && (!phishing || acknowledge)

  return (
    <>
      {header}
      {mailbox.needs_reauth && (
        <Alert tone="warning" icon={CircleAlert} className="mb-6">
          <p className="mb-2">Google pidió confirmar de nuevo el permiso.</p>
          <ConnectGmailButton label="Volver a conectar" className="max-w-xs" showHint={false} />
        </Alert>
      )}
      <div className="grid gap-6 xl:grid-cols-5">
        <Card className="xl:col-span-3" title="Nuevo mensaje" description={`Se enviará desde ${mailbox.user}`} icon={Send}>
          <div className="space-y-4">
            {[
              ['to', 'Para', 'destinatario@ejemplo.com (separe varios con comas)'],
              ['cc', 'CC (opcional)', 'copia@ejemplo.com'],
              ['subject', 'Asunto', 'Asunto del correo'],
            ].map(([field, label, placeholder]) => (
              <div key={field}>
                <label htmlFor={`compose-${field}`} className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-200">{label}</label>
                <input id={`compose-${field}`} className={cn('field', errors[field] && 'field-error')} placeholder={placeholder}
                  value={form[field]} onChange={update(field)} maxLength={field === 'subject' ? 300 : 2000} autoComplete="off" />
                {errors[field] && <p className="mt-1 text-xs text-rose-600 dark:text-rose-400">{errors[field]}</p>}
              </div>
            ))}
            <div>
              <label htmlFor="compose-body" className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-200">Mensaje</label>
              <textarea id="compose-body" rows={11} className={cn('field resize-y leading-relaxed', errors.body && 'field-error')}
                placeholder="Escriba su mensaje…" value={form.body} onChange={update('body')} maxLength={50000} />
              {errors.body && <p className="mt-1 text-xs text-rose-600 dark:text-rose-400">{errors.body}</p>}
            </div>

            {error && <Alert tone="error" icon={CircleAlert}>{error}</Alert>}

            {phishing && (
              <label className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-200">
                <input type="checkbox" className="mt-0.5 size-4 accent-rose-600" checked={acknowledge} onChange={(e) => setAcknowledge(e.target.checked)} />
                Entiendo que el modelo considera este mensaje como posible phishing y quiero enviarlo igualmente.
              </label>
            )}

            <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-4 dark:border-cyan-300/10">
              <button type="button" className="btn-secondary" onClick={runCheck} disabled={Boolean(busy)}>
                {busy === 'check' ? <LoaderCircle size={16} className="animate-spin" /> : <ScanSearch size={16} />}
                {checkIsCurrent ? 'Volver a revisar' : 'Revisar con IA'}
              </button>
              <button type="button" className={phishing ? 'btn-danger' : 'btn-primary'} onClick={send} disabled={!canSend || Boolean(busy)}
                title={!checkIsCurrent ? 'Primero revise el mensaje con la IA' : undefined}>
                {busy === 'send' ? <LoaderCircle size={16} className="animate-spin" /> : <Send size={16} />}
                {busy === 'send' ? 'Enviando…' : phishing ? 'Enviar de todos modos' : 'Enviar'}
              </button>
              <button type="button" className="btn-ghost" onClick={clear} disabled={Boolean(busy)}><Eraser size={16} /> Limpiar</button>
              {!checkIsCurrent && form.body.trim() && (
                <span className="text-xs text-slate-500 dark:text-slate-400">Revise el mensaje con la IA para poder enviarlo.</span>
              )}
            </div>
          </div>
        </Card>

        <Card className="xl:col-span-2" title="Revisión de la IA" description="El mismo modelo que analiza los correos recibidos" icon={ShieldCheck}>
          {checkIsCurrent ? (
            <CheckResult check={check} />
          ) : (
            <EmptyState icon={ScanSearch} title={check ? 'El mensaje cambió' : 'Aún sin revisar'}
              description={check ? 'Vuelva a revisarlo antes de enviarlo.' : 'Pulse «Revisar con IA» para analizar el mensaje antes de enviarlo.'} />
          )}
        </Card>
      </div>

      <Card className="mt-6" title="Enviados recientemente desde PhishiGuard" icon={Send} bodyClassName="p-0">
        {sent.loading && !sent.data && <Loading />}
        {sent.error && <ErrorState message={getErrorMessage(sent.error)} onRetry={sent.reload} />}
        {sent.data && sent.data.length === 0 && <EmptyState icon={Send} title="Todavía no ha enviado correos" />}
        {sent.data && sent.data.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-sm">
              <thead>
                <tr className="border-b border-slate-100 text-xs uppercase tracking-wide text-slate-500 dark:border-cyan-300/10 dark:text-slate-400">
                  <th className="px-5 py-3">Fecha</th><th className="px-3 py-3">Para</th><th className="px-3 py-3">Asunto</th>
                  <th className="px-3 py-3 text-right">P(phishing)</th><th className="px-5 py-3">Revisión</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-cyan-300/10">
                {sent.data.map((item) => (
                  <tr key={item.id}>
                    <td className="whitespace-nowrap px-5 py-3 text-slate-500 dark:text-slate-400">{formatDateTime(item.created_at)}</td>
                    <td className="px-3 py-3">{truncate(item.to_addresses, 40)}</td>
                    <td className="px-3 py-3">{truncate(item.subject, 50) || '(sin asunto)'}</td>
                    <td className="px-3 py-3 text-right tabular-nums">{formatPercent(item.phishing_probability)}</td>
                    <td className="px-5 py-3">
                      {item.risk_acknowledged ? (
                        <span className="inline-flex items-center gap-1 text-xs text-rose-600 dark:text-rose-400"><TriangleAlert size={13} /> Enviado pese al aviso</span>
                      ) : <ResultBadge result="legitimo" />}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <SentSuccessModal
        sent={success}
        onClose={() => setSuccess(null)}
        onWriteAnother={() => {
          setSuccess(null)
          document.getElementById('compose-to')?.focus()
        }}
      />
    </>
  )
}
