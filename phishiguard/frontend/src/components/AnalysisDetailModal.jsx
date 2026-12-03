import { Lock } from 'lucide-react'
import { api, getErrorMessage } from '../services/api'
import { useAsync } from '../hooks/useAsync'
import ExplanationPanel from './ExplanationPanel'
import ProbabilityMeter from './ProbabilityMeter'
import ProvenancePanel from './ProvenancePanel'
import { ErrorState, Loading, Modal, ResultBadge, RiskBadge } from './ui'
import { formatDateTime } from '../utils/format'

function Field({ label, children }) {
  return (
    <div>
      <dt className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</dt>
      <dd className="mt-0.5 break-words text-sm text-slate-800 dark:text-slate-100">{children}</dd>
    </div>
  )
}

export default function AnalysisDetailModal({ analysisId, onClose, onDelete }) {
  const { data, error, loading, reload } = useAsync(
    () => (analysisId ? api.getAnalysis(analysisId) : Promise.resolve(null)),
    [analysisId],
  )

  return (
    <Modal
      open={Boolean(analysisId)}
      onClose={onClose}
      title={`Detalle del análisis #${analysisId ?? ''}`}
      wide
      footer={
        <>
          {onDelete && data && (
            <button type="button" className="btn-danger" onClick={() => onDelete(data)}>
              Eliminar
            </button>
          )}
          <button type="button" className="btn-secondary" onClick={onClose}>
            Cerrar
          </button>
        </>
      }
    >
      {loading && <Loading />}
      {error && <ErrorState message={getErrorMessage(error)} onRetry={reload} />}
      {data && !loading && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center gap-2">
            <ResultBadge result={data.result} size="lg" />
            <RiskBadge level={data.risk_level} />
            {data.reliable === false && (
              <span className="inline-flex items-center gap-1 rounded-md bg-amber-50 px-2 py-0.5 text-xs font-semibold text-amber-700 ring-1 ring-amber-600/20 ring-inset dark:bg-amber-500/10 dark:text-amber-300">
                Poco fiable (otro idioma)
              </span>
            )}
          </div>
          <ProbabilityMeter probability={data.phishing_probability} riskLevel={data.risk_level} />
          <dl className="grid gap-4 sm:grid-cols-2">
            <Field label="Remitente">{data.sender || '—'}</Field>
            <Field label="Asunto">{data.subject || '—'}</Field>
            <Field label="Fecha y hora">{formatDateTime(data.created_at)}</Field>
            <Field label="Modelo">{data.model_name}</Field>
          </dl>
          <div>
            <p className="mb-2 text-xs font-medium text-slate-500 dark:text-slate-400">Contenido del correo</p>
            {data.body_stored ? (
              // Se muestra como texto plano: nunca se interpreta HTML procedente del correo.
              <pre className="max-h-64 overflow-auto whitespace-pre-wrap break-words rounded-lg bg-slate-50 p-3 font-sans text-sm text-slate-700 dark:bg-slate-950/40 dark:text-slate-300">
                {data.body}
              </pre>
            ) : (
              <p className="flex items-center gap-2 rounded-lg bg-slate-50 p-3 text-sm text-slate-500 dark:bg-slate-950/40 dark:text-slate-400">
                <Lock size={14} /> El cuerpo no se almacenó por privacidad ({data.body_length} caracteres analizados).
              </p>
            )}
          </div>
          <div>
            <p className="mb-2 text-xs font-medium text-slate-500 dark:text-slate-400">Procedencia y señales de estafa</p>
            <ProvenancePanel provenance={data.provenance} />
          </div>
          <div>
            <p className="mb-2 text-xs font-medium text-slate-500 dark:text-slate-400">Explicación del modelo</p>
            <ExplanationPanel explanation={data.explanation} reliable={data.reliable} language={data.language} />
          </div>
        </div>
      )}
    </Modal>
  )
}
