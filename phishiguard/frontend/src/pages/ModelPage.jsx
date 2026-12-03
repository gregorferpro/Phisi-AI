import {
  BrainCircuit,
  CircleCheck,
  Database,
  ExternalLink,
  Image,
  Info,
  Layers,
  Scale,
  Target,
  TriangleAlert,
} from 'lucide-react'
import ConfusionMatrix from '../components/ConfusionMatrix'
import { Alert, Card, ErrorState, Loading, PageHeader, StatCard } from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { api, getErrorMessage } from '../services/api'
import { cn, formatDateTime, formatNumber, formatPercent } from '../utils/format'

const fmt = (value) => (value == null ? '—' : value.toFixed(4).replace('.', ','))
const meanStd = (metric) => (metric ? `${fmt(metric.mean)} ± ${fmt(metric.std)}` : '—')

function loadModelData() {
  return Promise.all([
    api.modelInfo(),
    api.modelMetrics().catch((error) => {
      if (error.response?.status === 404) return null
      throw error
    }),
  ]).then(([info, metrics]) => ({ info, metrics }))
}

function KeyValue({ label, value }) {
  return (
    <div className="flex justify-between gap-4 border-b border-slate-100 py-2 text-sm last:border-0 dark:border-cyan-300/10">
      <span className="text-slate-500 dark:text-slate-400">{label}</span>
      <span className="text-right font-medium break-all text-slate-800 dark:text-slate-100">{value}</span>
    </div>
  )
}

export default function ModelPage() {
  const { data, error, loading, reload } = useAsync(loadModelData, [])

  const header = (
    <PageHeader
      title="Modelo de IA"
      description="Información y métricas reales generadas por los scripts de entrenamiento y evaluación (archivos JSON del backend)."
      actions={
        <a href={api.docsUrl} target="_blank" rel="noreferrer" className="btn-secondary">
          <ExternalLink size={15} /> API (Swagger)
        </a>
      }
    />
  )

  if (loading && !data) return <>{header}<Loading /></>
  if (error) return <>{header}<Card><ErrorState message={getErrorMessage(error)} onRetry={reload} /></Card></>

  const { info, metrics } = data
  const meta = info.metadata
  if (!meta) {
    return (
      <>
        {header}
        <Alert tone="warning" icon={TriangleAlert}>
          <p className="font-medium">No hay un modelo entrenado.</p>
          <p className="mt-1">{info.error}</p>
          <p className="mt-2 font-mono text-xs">cd backend · python -m scripts.import_dataset · python -m scripts.train_model</p>
        </Alert>
      </>
    )
  }

  const evaluation = metrics?.evaluation
  const training = metrics?.training
  const dataset = metrics?.dataset ?? meta.dataset
  const report = evaluation?.classification_report

  return (
    <>
      {header}

      {!info.loaded && (
        <Alert tone="error" icon={TriangleAlert} className="mb-6">
          El modelo no está cargado en el backend: {info.error}
        </Alert>
      )}

      <Card title={meta.model_display_name} description={`Algoritmo ${meta.algorithm} dentro de un Pipeline TF-IDF + clasificador`} icon={BrainCircuit}
        actions={
          info.loaded && (
            <span className="inline-flex items-center gap-1.5 rounded-md bg-emerald-50 px-2 py-1 text-xs font-medium text-emerald-700 ring-1 ring-emerald-600/20 ring-inset dark:bg-emerald-500/10 dark:text-emerald-300">
              <CircleCheck size={14} /> Cargado · SHA-256 verificado
            </span>
          )
        }
      >
        <div className="grid gap-x-8 sm:grid-cols-2">
          <KeyValue label="Fecha de entrenamiento" value={formatDateTime(meta.trained_at)} />
          <KeyValue label="Conjunto de entrenamiento" value={`${formatNumber(meta.train_size)} correos`} />
          <KeyValue label="Conjunto de prueba" value={`${formatNumber(meta.test_size_records)} correos (${meta.test_size * 100} %)`} />
          <KeyValue label="Clases" value="0 = legítimo · 1 = phishing" />
          <KeyValue label="Tamaño del vocabulario TF-IDF" value={formatNumber(meta.vocabulary_size)} />
          <KeyValue label="random_state" value={meta.random_state} />
          <KeyValue label="Umbral de decisión" value={formatPercent(info.decision_threshold, 0)} />
          <KeyValue label="SHA-256" value={<span className="font-mono text-xs">{meta.sha256.slice(0, 24)}…</span>} />
        </div>
        <p className="mt-4 text-sm text-slate-600 dark:text-slate-300">
          <span className="font-medium">Selección: </span>{meta.selection_reason}
        </p>
      </Card>

      {!evaluation ? (
        <Alert tone="warning" icon={TriangleAlert} className="mt-6">
          No hay métricas guardadas. Ejecute <span className="font-mono">python -m scripts.evaluate_model</span> en la carpeta backend.
        </Alert>
      ) : (
        <>
          <h2 className="mt-8 mb-3 text-sm font-semibold text-slate-900 dark:text-white">
            Evaluación en el conjunto de prueba ({formatNumber(evaluation.test_set.records)} correos no vistos en el entrenamiento)
          </h2>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <StatCard label="Accuracy" value={formatPercent(evaluation.accuracy, 2)} icon={Target} />
            <StatCard label="Precision (phishing)" value={formatPercent(evaluation.precision, 2)} icon={Scale} tone="green" />
            <StatCard label="Recall (phishing)" value={formatPercent(evaluation.recall, 2)} icon={Target} tone="green" />
            <StatCard label="F1-score (phishing)" value={formatPercent(evaluation.f1, 2)} icon={Layers} tone="amber" />
            <StatCard label="ROC AUC" value={evaluation.roc_auc != null ? fmt(evaluation.roc_auc) : '—'} icon={BrainCircuit} />
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-2">
            <Card title="Matriz de confusión" description="Filas: etiqueta real · columnas: predicción" icon={Layers}
              actions={
                <button
                  type="button"
                  className="btn-ghost px-2.5 py-1.5 text-xs"
                  onClick={() => api.confusionMatrixBlob().then((blob) => window.open(URL.createObjectURL(blob), '_blank'))}
                >
                  <Image size={14} /> PNG
                </button>
              }
            >
              <ConfusionMatrix matrix={evaluation.confusion_matrix.matrix} />
            </Card>
            <Card title="Errores del modelo" description="Impacto práctico de cada tipo de error" icon={TriangleAlert}>
              <div className="grid grid-cols-2 gap-4">
                <div className="rounded-lg bg-rose-50 p-4 dark:bg-rose-500/10">
                  <p className="text-xs font-medium text-rose-700 dark:text-rose-300">Falsos positivos</p>
                  <p className="mt-1 text-2xl font-semibold tabular-nums text-slate-900 dark:text-white">{formatNumber(evaluation.false_positives)}</p>
                  <p className="text-xs text-slate-600 dark:text-slate-300">Tasa: {formatPercent(evaluation.false_positive_rate, 2)} de los legítimos</p>
                </div>
                <div className="rounded-lg bg-amber-50 p-4 dark:bg-amber-500/10">
                  <p className="text-xs font-medium text-amber-700 dark:text-amber-300">Falsos negativos</p>
                  <p className="mt-1 text-2xl font-semibold tabular-nums text-slate-900 dark:text-white">{formatNumber(evaluation.false_negatives)}</p>
                  <p className="text-xs text-slate-600 dark:text-slate-300">Tasa: {formatPercent(evaluation.false_negative_rate, 2)} de los phishing</p>
                </div>
              </div>
              <p className="mt-4 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                Un <strong>falso positivo</strong> marca como phishing un correo legítimo (molestia, pérdida de confianza). Un{' '}
                <strong>falso negativo</strong> deja pasar un phishing (riesgo de seguridad). Las métricas se calcularon con un umbral de{' '}
                {formatPercent(evaluation.decision_threshold, 0)} sobre la probabilidad de phishing.
              </p>
            </Card>
          </div>

          {training && (
            <Card className="mt-6" title="Comparación de algoritmos" description="Validación cruzada estratificada sobre entrenamiento y evaluación en prueba" icon={Scale} bodyClassName="p-0">
              <div className="overflow-x-auto">
                <table className="w-full min-w-[760px] text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-100 text-xs uppercase tracking-wide text-slate-500 dark:border-cyan-300/10 dark:text-slate-400">
                      <th className="px-5 py-3">Modelo</th>
                      <th className="px-3 py-3">F1 CV</th>
                      <th className="px-3 py-3">Precision CV</th>
                      <th className="px-3 py-3">Recall CV</th>
                      <th className="px-3 py-3">Accuracy prueba</th>
                      <th className="px-3 py-3">F1 prueba</th>
                      <th className="px-3 py-3 text-right">FP</th>
                      <th className="px-5 py-3 text-right">FN</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-cyan-300/10">
                    {Object.entries(training.models).map(([key, model]) => {
                      const selected = key === training.selected_model
                      return (
                        <tr key={key} className={cn(selected && 'bg-emerald-50/60 dark:bg-emerald-500/5')}>
                          <td className="px-5 py-3 font-medium text-slate-800 dark:text-slate-100">
                            {model.display_name}
                            {selected && (
                              <span className="ml-2 rounded bg-emerald-600 px-1.5 py-0.5 text-[10px] font-semibold text-white">SELECCIONADO</span>
                            )}
                          </td>
                          <td className="px-3 py-3 tabular-nums">{meanStd(model.cross_validation.f1)}</td>
                          <td className="px-3 py-3 tabular-nums">{meanStd(model.cross_validation.precision)}</td>
                          <td className="px-3 py-3 tabular-nums">{meanStd(model.cross_validation.recall)}</td>
                          <td className="px-3 py-3 tabular-nums">{fmt(model.test.accuracy)}</td>
                          <td className="px-3 py-3 tabular-nums">{fmt(model.test.f1)}</td>
                          <td className="px-3 py-3 text-right tabular-nums">{formatNumber(model.test.false_positives)}</td>
                          <td className="px-5 py-3 text-right tabular-nums">{formatNumber(model.test.false_negatives)}</td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
              <p className="flex gap-2 border-t border-slate-100 px-5 py-3 text-xs text-slate-500 dark:border-cyan-300/10 dark:text-slate-400">
                <Info size={14} className="mt-0.5 shrink-0" /> {training.selection_criterion}
              </p>
            </Card>
          )}

          <div className="mt-6 grid gap-6 lg:grid-cols-2">
            {report && (
              <Card title="Classification report" description="Calculado con scikit-learn sobre el conjunto de prueba" icon={Layers} bodyClassName="p-0">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-100 text-xs uppercase tracking-wide text-slate-500 dark:border-cyan-300/10 dark:text-slate-400">
                      <th className="px-5 py-3">Clase</th>
                      <th className="px-3 py-3">Precision</th>
                      <th className="px-3 py-3">Recall</th>
                      <th className="px-3 py-3">F1</th>
                      <th className="px-5 py-3 text-right">Soporte</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-cyan-300/10">
                    {['legitimo', 'phishing', 'macro avg', 'weighted avg'].map((name) => (
                      <tr key={name}>
                        <td className="px-5 py-2.5 font-medium capitalize text-slate-800 dark:text-slate-100">{name}</td>
                        <td className="px-3 py-2.5 tabular-nums">{fmt(report[name].precision)}</td>
                        <td className="px-3 py-2.5 tabular-nums">{fmt(report[name].recall)}</td>
                        <td className="px-3 py-2.5 tabular-nums">{fmt(report[name]['f1-score'])}</td>
                        <td className="px-5 py-2.5 text-right tabular-nums">{formatNumber(report[name].support)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </Card>
            )}

            <Card title="Dataset y preparación" icon={Database}>
              {dataset ? (
                <>
                  <KeyValue
                    label="Dataset"
                    value={
                      dataset.url?.startsWith('http') ? (
                        <a href={dataset.url} target="_blank" rel="noreferrer" className="text-emerald-600 hover:underline dark:text-emerald-400">
                          {dataset.name}
                        </a>
                      ) : (
                        dataset.name
                      )
                    }
                  />
                  <KeyValue label="Licencia" value={dataset.license ?? '—'} />
                  {dataset.original_records != null && <KeyValue label="Registros originales" value={formatNumber(dataset.original_records)} />}
                  {dataset.removed && (
                    <KeyValue
                      label="Eliminados en la preparación"
                      value={`${formatNumber(dataset.removed.total)} (vacíos ${dataset.removed.empty_text}, contradictorios ${dataset.removed.conflicting_duplicates}, duplicados ${dataset.removed.duplicates}, etiqueta inválida ${dataset.removed.unknown_label})`}
                    />
                  )}
                  <KeyValue label="Registros utilizados" value={formatNumber(dataset.records)} />
                  {dataset.class_distribution && (
                    <KeyValue
                      label="Distribución"
                      value={`${formatNumber(dataset.class_distribution.legitimo)} legítimos · ${formatNumber(dataset.class_distribution.phishing)} phishing`}
                    />
                  )}
                </>
              ) : (
                <p className="text-sm text-slate-500">Sin información del dataset.</p>
              )}
              <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
                Vectorizador: n-gramas {meta.vectorizer_params?.ngram_range?.join('–')}, min_df {meta.vectorizer_params?.min_df}, máx.{' '}
                {formatNumber(meta.vectorizer_params?.max_features)} características, stop words {meta.vectorizer_params?.stop_words}.
              </p>
            </Card>
          </div>
        </>
      )}
    </>
  )
}
