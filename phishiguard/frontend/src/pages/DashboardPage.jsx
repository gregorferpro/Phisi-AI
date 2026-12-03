import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Activity,
  ChartPie,
  ChevronRight,
  History,
  Inbox,
  Languages,
  Mail,
  MoreVertical,
  ScanSearch,
  ShieldCheck,
  Target,
  TriangleAlert,
} from 'lucide-react'
import ConnectGmailButton from '../components/ConnectGmailButton'
import AnalysisDetailModal from '../components/AnalysisDetailModal'
import { ClassificationDonut, TrendChart } from '../components/charts'
import { Card, EmptyState, ErrorState, Loading, PageHeader, StatCard } from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { useAutoRefresh } from '../hooks/useAutoRefresh'
import { api, getErrorMessage } from '../services/api'
import { cn, formatNumber, formatPercent, truncate } from '../utils/format'

const PERIODS = [7, 14, 30]

function LinkGmailBanner() {
  const { data } = useAsync(() => api.mailboxStatus(), [])
  if (!data || !data.google_configured || data.linked) return null
  return (
    <div className="glass animate-fade-in mb-6 flex flex-wrap items-center justify-between gap-4 rounded-2xl p-5">
      <div className="flex items-center gap-3">
        <span className="rounded-full bg-emerald-50 p-2.5 text-emerald-600 dark:bg-cyan-400/15 dark:text-cyan-300 dark:ring-1 dark:ring-cyan-300/40">
          <Inbox size={22} />
        </span>
        <div>
          <p className="font-semibold text-slate-900 dark:text-white">Vincule su Gmail</p>
          <p className="text-sm text-slate-600 dark:text-slate-300">Un clic y PhishiGuard revisará sus correos y marcará los sospechosos.</p>
        </div>
      </div>
      <ConnectGmailButton className="w-full sm:w-72" />
    </div>
  )
}

function ResultPill({ result }) {
  const phishing = result === 'phishing'
  const Icon = phishing ? TriangleAlert : ShieldCheck
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ring-1 ring-inset',
        phishing
          ? 'bg-rose-50 text-rose-700 ring-rose-600/20 dark:bg-rose-500/15 dark:text-rose-300 dark:ring-rose-400/40'
          : 'bg-emerald-50 text-emerald-700 ring-emerald-600/20 dark:bg-emerald-500/15 dark:text-emerald-300 dark:ring-emerald-400/40',
      )}
    >
      <Icon size={13} />
      {phishing ? 'Phishing' : 'Legítimo'}
    </span>
  )
}

function RecentList({ items, onView }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[620px] text-left text-sm">
        <thead>
          <tr className="text-xs font-medium text-slate-500 dark:text-slate-400">
            <th className="px-5 py-3 font-medium">Correo</th>
            <th className="px-3 py-3 font-medium">Resultado</th>
            <th className="px-3 py-3 font-medium">Fecha y hora</th>
            <th className="px-5 py-3" />
          </tr>
        </thead>
        <tbody>
          {items.map((item) => {
            const phishing = item.result === 'phishing'
            const date = new Date(item.created_at)
            return (
              <tr key={item.id} className="border-t border-slate-100 transition hover:bg-slate-50 dark:border-cyan-300/10 dark:hover:bg-cyan-400/5">
                <td className="max-w-sm px-5 py-3">
                  <div className="flex items-center gap-3">
                    <span
                      className={cn(
                        'flex size-9 shrink-0 items-center justify-center rounded-lg',
                        phishing
                          ? 'bg-rose-50 text-rose-600 dark:bg-rose-500/15 dark:text-rose-300'
                          : 'bg-emerald-50 text-emerald-600 dark:bg-emerald-500/15 dark:text-emerald-300',
                      )}
                    >
                      <Mail size={17} />
                    </span>
                    <div className="min-w-0">
                      <p className="truncate font-medium text-slate-800 dark:text-slate-100">{item.subject || '(sin asunto)'}</p>
                      <p className="truncate text-xs text-slate-500 dark:text-slate-400">
                        {truncate(item.sender, 48) || 'remitente no indicado'}
                      </p>
                    </div>
                  </div>
                </td>
                <td className="px-3 py-3">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <ResultPill result={item.result} />
                    {item.reliable === false && (
                      <span
                        className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-700 dark:bg-amber-500/10 dark:text-amber-300"
                        title="El correo no está en inglés: el modelo no es fiable en este idioma"
                      >
                        <Languages size={10} /> Poco fiable
                      </span>
                    )}
                  </div>
                </td>
                <td className="whitespace-nowrap px-3 py-3 text-slate-600 dark:text-slate-300">
                  <p>{date.toLocaleDateString('es-ES', { day: '2-digit', month: 'short', year: 'numeric' })}</p>
                  <p className="text-xs text-slate-400">{date.toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' })}</p>
                </td>
                <td className="px-5 py-3 text-right">
                  <button
                    type="button"
                    className="btn-ghost p-1.5"
                    onClick={() => onView(item.id)}
                    title="Ver detalle"
                    aria-label="Ver detalle"
                  >
                    <MoreVertical size={17} />
                  </button>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

export default function DashboardPage() {
  const [days, setDays] = useState(7)
  const { data, error, loading, reload } = useAsync(() => api.stats(days), [days])
  const { data: metrics } = useAsync(() => api.modelMetrics().catch(() => null), [])
  useAutoRefresh(reload)
  const [selectedId, setSelectedId] = useState(null)

  const header = (
    <PageHeader
      title="Centro de seguridad"
      description="Protege tu bandeja de entrada con inteligencia artificial"
      actions={
        <Link to="/analizar" className="btn-primary px-5 py-2.5">
          <ScanSearch size={17} /> Analizar correo
        </Link>
      }
    />
  )

  if (loading && !data) return <>{header}<Loading /></>
  if (error) return <>{header}<Card><ErrorState message={getErrorMessage(error)} onRetry={reload} /></Card></>

  const accuracy = metrics?.evaluation?.accuracy
  const empty = data.total === 0
  return (
    <>
      {header}
      <LinkGmailBanner />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Correos analizados" value={formatNumber(data.total)} icon={Mail} tone="navy" />
        <StatCard label="Amenazas detectadas" value={formatNumber(data.phishing)} icon={TriangleAlert} tone="red" />
        <StatCard label="Correos legítimos" value={formatNumber(data.legitimo)} icon={ShieldCheck} tone="green" />
        <StatCard
          label="Precisión del modelo"
          value={formatPercent(accuracy, 1)}
          icon={Target}
          tone="amber"
          hint={accuracy == null ? 'Sin evaluación disponible' : 'Accuracy en el conjunto de prueba'}
        />
      </div>

      {empty ? (
        <Card className="mt-6">
          <EmptyState
            icon={ScanSearch}
            title="Aún no hay análisis registrados"
            description="Cuando analice correos, aquí aparecerán las métricas, gráficas y los últimos resultados."
            action={<Link to="/analizar" className="btn-primary"><ScanSearch size={16} /> Analizar el primer correo</Link>}
          />
        </Card>
      ) : (
        <>
          <div className="mt-6 grid gap-6 lg:grid-cols-5">
            <Card
              className="min-w-0 lg:col-span-3"
              title="Actividad de análisis"
              icon={Activity}
              actions={
                <select
                  className="field w-auto py-1.5 text-xs"
                  value={days}
                  onChange={(event) => setDays(Number(event.target.value))}
                  aria-label="Periodo"
                >
                  {PERIODS.map((value) => (
                    <option key={value} value={value}>Últimos {value} días</option>
                  ))}
                </select>
              }
            >
              <TrendChart data={data.by_day} />
            </Card>
            <Card className="min-w-0 lg:col-span-2" title="Clasificación de correos" icon={ChartPie}>
              <ClassificationDonut phishing={data.phishing} legitimo={data.legitimo} />
            </Card>
          </div>
          <Card
            className="mt-6"
            title="Análisis recientes"
            icon={History}
            bodyClassName="p-0"
            actions={
              <Link
                to="/historial"
                className="inline-flex items-center gap-1 text-sm font-medium text-emerald-700 hover:underline dark:text-lime-300"
              >
                Ver historial completo <ChevronRight size={15} />
              </Link>
            }
          >
            <RecentList items={data.recent} onView={setSelectedId} />
          </Card>
        </>
      )}

      <AnalysisDetailModal analysisId={selectedId} onClose={() => setSelectedId(null)} />
    </>
  )
}
