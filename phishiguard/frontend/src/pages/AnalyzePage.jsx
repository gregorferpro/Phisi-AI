import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  CircleAlert,
  ClipboardPaste,
  Eraser,
  FlaskConical,
  Lock,
  Mail,
  ScanSearch,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  TriangleAlert,
} from 'lucide-react'
import ExplanationPanel from '../components/ExplanationPanel'
import ProbabilityMeter from '../components/ProbabilityMeter'
import ProvenancePanel from '../components/ProvenancePanel'
import { Alert, Card, EmptyState, Loading, PageHeader, RiskBadge, SegmentedControl } from '../components/ui'
import { DEMO_EMAILS, toRawEmail } from '../data/demoEmails'
import { useApiStatus } from '../hooks/useApiStatus'
import { useSettings } from '../hooks/useSettings'
import { api, getErrorMessage } from '../services/api'
import { cn, formatDateTime } from '../utils/format'

const LIMITS = { sender: 320, subject: 500, body: 50000, raw: 200000, minBody: 10 }
const EMAIL_PATTERN = /[\w.+-]+@[\w-]+(\.[\w-]+)+/
const EMPTY_FORM = { sender: '', subject: '', body: '', raw: '' }

function validate(mode, form) {
  const errors = {}
  if (mode === 'fields') {
    const body = form.body.trim()
    if (!body) errors.body = 'Ingrese el contenido del correo.'
    else if (body.length < LIMITS.minBody) errors.body = `El contenido debe tener al menos ${LIMITS.minBody} caracteres.`
    else if (body.length > LIMITS.body) errors.body = `Máximo ${LIMITS.body.toLocaleString('es-ES')} caracteres.`
    if (form.sender.trim() && !EMAIL_PATTERN.test(form.sender)) errors.sender = 'La dirección no tiene un formato de correo válido.'
    if (form.sender.length > LIMITS.sender) errors.sender = `Máximo ${LIMITS.sender} caracteres.`
    if (form.subject.length > LIMITS.subject) errors.subject = `Máximo ${LIMITS.subject} caracteres.`
  } else {
    if (form.raw.trim().length < LIMITS.minBody) errors.raw = 'Pegue el correo completo, con cabeceras (From, Subject…) y cuerpo.'
    if (form.raw.length > LIMITS.raw) errors.raw = `Máximo ${LIMITS.raw.toLocaleString('es-ES')} caracteres.`
  }
  return errors
}

function FieldError({ message }) {
  return message ? <p className="mt-1 text-xs text-rose-600 dark:text-rose-400">{message}</p> : null
}

function ResultPanel({ result, loading, error }) {
  if (loading) return <Loading label="Ejecutando el modelo…" className="py-24" />
  if (error) {
    return (
      <Alert tone="error" icon={CircleAlert}>
        <p className="font-medium">No se pudo completar el análisis</p>
        <p className="mt-1">{error}</p>
      </Alert>
    )
  }
  if (!result) {
    return (
      <EmptyState
        icon={ScanSearch}
        title="Sin resultados todavía"
        description="Complete el formulario y pulse «Analizar con IA». El correo se procesará con el modelo entrenado en el backend."
      />
    )
  }

  const phishing = result.result === 'phishing'
  const Icon = phishing ? ShieldAlert : ShieldCheck
  return (
    <div className="animate-fade-in space-y-6">
      <div
        className={cn(
          'flex items-center gap-4 rounded-xl p-4 ring-1 ring-inset',
          phishing
            ? 'bg-rose-50 text-rose-700 ring-rose-600/20 dark:bg-rose-500/10 dark:text-rose-300 dark:ring-rose-400/25'
            : 'bg-emerald-50 text-emerald-700 ring-emerald-600/20 dark:bg-emerald-500/10 dark:text-emerald-300 dark:ring-emerald-400/25',
        )}
      >
        <Icon size={40} strokeWidth={1.6} />
        <div>
          <p className="text-xs font-medium uppercase tracking-wider opacity-80">Clasificación del modelo</p>
          <p className="text-2xl font-bold tracking-wide">{result.label}</p>
        </div>
        <div className="ml-auto">
          <RiskBadge level={result.risk_level} />
        </div>
      </div>

      <ProbabilityMeter
        probability={result.phishing_probability}
        riskLevel={result.risk_level}
        threshold={result.explanation?.decision_threshold}
      />

      <dl className="grid grid-cols-2 gap-4 text-sm">
        <div>
          <dt className="text-xs text-slate-500 dark:text-slate-400">Fecha y hora</dt>
          <dd className="font-medium text-slate-800 dark:text-slate-100">{formatDateTime(result.created_at)}</dd>
        </div>
        <div>
          <dt className="text-xs text-slate-500 dark:text-slate-400">Modelo</dt>
          <dd className="font-medium text-slate-800 dark:text-slate-100">{result.model_name}</dd>
        </div>
        <div>
          <dt className="text-xs text-slate-500 dark:text-slate-400">Registro</dt>
          <dd>
            <Link to={`/historial?id=${result.id}`} className="font-medium text-emerald-600 hover:underline dark:text-emerald-400">
              Análisis #{result.id}
            </Link>
          </dd>
        </div>
        <div>
          <dt className="text-xs text-slate-500 dark:text-slate-400">Contenido guardado</dt>
          <dd className="flex items-center gap-1 font-medium text-slate-800 dark:text-slate-100">
            {result.body_stored ? 'Sí' : <><Lock size={13} /> No (privacidad)</>}
          </dd>
        </div>
      </dl>

      <div>
        <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">Procedencia y estafa</p>
        <ProvenancePanel provenance={result.provenance} />
      </div>

      <div>
        <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">Explicación del modelo</p>
        <ExplanationPanel explanation={result.explanation} reliable={result.reliable} language={result.language} />
      </div>

      <Alert tone="warning" icon={TriangleAlert}>
        Resultado orientativo: ningún análisis automático garantiza que un correo sea 100 % seguro. Ante la duda, no abra
        enlaces ni adjuntos y verifique con el remitente por otro canal.
      </Alert>
    </div>
  )
}

export default function AnalyzePage() {
  const { settings } = useSettings()
  const { status, health } = useApiStatus()
  const [mode, setMode] = useState('fields')
  const [form, setForm] = useState(EMPTY_FORM)
  const [storeBody, setStoreBody] = useState(settings.storeBody)
  const [errors, setErrors] = useState({})
  const [result, setResult] = useState(null)
  const [serverError, setServerError] = useState(null)
  const [loading, setLoading] = useState(false)

  const modelUnavailable = status === 'online' && health && !health.model_loaded
  const update = (field) => (event) => {
    setForm((current) => ({ ...current, [field]: event.target.value }))
    setErrors((current) => ({ ...current, [field]: undefined }))
  }

  const loadDemo = (key) => {
    const demo = DEMO_EMAILS[key]
    setForm({ sender: demo.sender, subject: demo.subject, body: demo.body, raw: toRawEmail(demo) })
    setErrors({})
  }

  const clear = () => {
    setForm(EMPTY_FORM)
    setErrors({})
    setResult(null)
    setServerError(null)
  }

  const submit = async (event) => {
    event.preventDefault()
    const validation = validate(mode, form)
    setErrors(validation)
    if (Object.keys(validation).length) return

    const payload =
      mode === 'fields'
        ? { sender: form.sender.trim() || null, subject: form.subject.trim() || null, body: form.body, store_body: storeBody }
        : { raw_email: form.raw, store_body: storeBody }

    setLoading(true)
    setServerError(null)
    try {
      setResult(await api.analyze(payload))
    } catch (error) {
      setResult(null)
      setServerError(getErrorMessage(error))
      const fieldErrors = error.response?.data?.errors
      if (Array.isArray(fieldErrors)) {
        const mapped = {}
        fieldErrors.forEach(({ field, message }) => {
          const key = field === 'raw_email' ? 'raw' : field
          if (key && key in EMPTY_FORM) mapped[key] = message
        })
        setErrors(mapped)
      }
    } finally {
      setLoading(false)
    }
  }

  const bodyLength = mode === 'fields' ? form.body.length : form.raw.length
  const bodyLimit = mode === 'fields' ? LIMITS.body : LIMITS.raw

  return (
    <>
      <PageHeader
        title="Analizar correo"
        description="El texto se envía al backend, se limpia con el mismo preprocesamiento del entrenamiento, se vectoriza con TF-IDF y se clasifica con el modelo entrenado."
      />

      {modelUnavailable && (
        <Alert tone="warning" icon={TriangleAlert} className="mb-6">
          El modelo de IA no está cargado en el backend: {health.model_error}
        </Alert>
      )}

      <div className="grid gap-6 xl:grid-cols-5">
        <Card
          className="xl:col-span-3"
          title="Datos del correo"
          description="El contenido se trata como texto no confiable: no se abren enlaces ni adjuntos."
          icon={Mail}
          actions={
            <SegmentedControl
              value={mode}
              onChange={(value) => {
                setMode(value)
                setErrors({})
              }}
              options={[
                { value: 'fields', label: 'Campos', icon: Mail },
                { value: 'raw', label: 'Correo completo', icon: ClipboardPaste },
              ]}
            />
          }
        >
          <form onSubmit={submit} noValidate className="space-y-4">
            {mode === 'fields' ? (
              <>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label htmlFor="sender" className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-200">
                      Dirección del remitente <span className="font-normal text-slate-400">(opcional)</span>
                    </label>
                    <input
                      id="sender"
                      className={cn('field', errors.sender && 'field-error')}
                      placeholder="nombre@dominio.com"
                      value={form.sender}
                      onChange={update('sender')}
                      maxLength={LIMITS.sender}
                      autoComplete="off"
                    />
                    <FieldError message={errors.sender} />
                  </div>
                  <div>
                    <label htmlFor="subject" className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-200">
                      Asunto <span className="font-normal text-slate-400">(opcional)</span>
                    </label>
                    <input
                      id="subject"
                      className={cn('field', errors.subject && 'field-error')}
                      placeholder="Asunto del correo"
                      value={form.subject}
                      onChange={update('subject')}
                      maxLength={LIMITS.subject}
                      autoComplete="off"
                    />
                    <FieldError message={errors.subject} />
                  </div>
                </div>
                <div>
                  <label htmlFor="body" className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-200">
                    Contenido del correo
                  </label>
                  <textarea
                    id="body"
                    rows={12}
                    className={cn('field resize-y font-mono text-[13px] leading-relaxed', errors.body && 'field-error')}
                    placeholder="Pegue aquí el cuerpo del correo…"
                    value={form.body}
                    onChange={update('body')}
                  />
                  <FieldError message={errors.body} />
                </div>
              </>
            ) : (
              <div>
                <label htmlFor="raw" className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-200">
                  Correo completo (cabeceras + cuerpo)
                </label>
                <textarea
                  id="raw"
                  rows={16}
                  className={cn('field resize-y font-mono text-[13px] leading-relaxed', errors.raw && 'field-error')}
                  placeholder={'From: remitente@dominio.com\nSubject: Asunto del correo\n\nCuerpo del mensaje…'}
                  value={form.raw}
                  onChange={update('raw')}
                />
                <FieldError message={errors.raw} />
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  El backend extrae remitente, asunto y cuerpo (texto plano o HTML convertido a texto). Los adjuntos se ignoran.
                </p>
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-slate-500 dark:text-slate-400">
              <label className="inline-flex cursor-pointer items-center gap-2">
                <input
                  type="checkbox"
                  className="size-4 rounded border-slate-300 accent-emerald-600"
                  checked={storeBody}
                  onChange={(event) => setStoreBody(event.target.checked)}
                />
                Guardar el contenido completo en el historial
              </label>
              <span className="tabular-nums">
                {bodyLength.toLocaleString('es-ES')} / {bodyLimit.toLocaleString('es-ES')} caracteres
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-4 dark:border-cyan-300/10">
              <button type="submit" className="btn-primary" disabled={loading || modelUnavailable}>
                <Sparkles size={16} />
                {loading ? 'Analizando…' : 'Analizar con IA'}
              </button>
              <button type="button" className="btn-secondary" onClick={clear} disabled={loading}>
                <Eraser size={16} /> Limpiar
              </button>
              <div className="ml-auto flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1 text-xs text-slate-400" title="Correos sintéticos redactados para la demostración">
                  <FlaskConical size={13} /> Demo:
                </span>
                {Object.entries(DEMO_EMAILS).map(([key, demo]) => (
                  <button key={key} type="button" className="btn-ghost px-2.5 py-1.5 text-xs" onClick={() => loadDemo(key)} disabled={loading}>
                    {demo.label}
                  </button>
                ))}
              </div>
            </div>
          </form>
        </Card>

        <Card className="xl:col-span-2" title="Resultado del análisis" description="Predicción real del modelo cargado en el backend." icon={ScanSearch}>
          <ResultPanel result={result} loading={loading} error={serverError} />
        </Card>
      </div>
    </>
  )
}
