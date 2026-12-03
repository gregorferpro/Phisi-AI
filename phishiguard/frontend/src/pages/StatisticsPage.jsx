import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Activity, ChartColumn, ChartPie, Gauge, History, Mail, Percent, ScanSearch, TriangleAlert } from 'lucide-react'
import AnalysesTable from '../components/AnalysesTable'
import AnalysisDetailModal from '../components/AnalysisDetailModal'
import { ActivityChart, DistributionChart, RiskChart } from '../components/charts'
import { Card, EmptyState, ErrorState, Loading, PageHeader, SegmentedControl, StatCard } from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { useAutoRefresh } from '../hooks/useAutoRefresh'
import { useSettings } from '../hooks/useSettings'
import { api, getErrorMessage } from '../services/api'
import { formatNumber, formatPercent } from '../utils/format'

const RANGES = [
  { value: 7, label: '7 días' },
  { value: 30, label: '30 días' },
  { value: 90, label: '90 días' },
]

export default function StatisticsPage() {
  const { settings } = useSettings()
  const [days, setDays] = useState(settings.statsDays)
  const [selectedId, setSelectedId] = useState(null)
  const { data, error, loading, reload } = useAsync(() => api.stats(days), [days])
  useAutoRefresh(reload)

  const header = (
    <PageHeader
      title="Estadísticas"
      description="Indicadores calculados por el backend a partir de los registros reales de la base de datos."
      actions={<SegmentedControl options={RANGES} value={days} onChange={setDays} />}
    />
  )

  if (loading && !data) return <>{header}<Loading /></>
  if (error) return <>{header}<Card><ErrorState message={getErrorMessage(error)} onRetry={reload} /></Card></>

  if (data.total === 0) {
    return (
      <>
        {header}
        <Card>
          <EmptyState
            icon={ChartColumn}
            title="No hay datos para calcular estadísticas"
            description="Analice algunos correos para ver su evolución y distribución."
            action={<Link to="/analizar" className="btn-primary"><ScanSearch size={16} /> Analizar correo</Link>}
          />
        </Card>
      </>
    )
  }

  const inRange = data.by_day.reduce((sum, day) => sum + day.total, 0)
  return (
    <>
      {header}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Total de análisis" value={formatNumber(data.total)} icon={Mail} hint={`${formatNumber(inRange)} en los últimos ${days} días`} />
        <StatCard label="Phishing" value={`${data.phishing_percentage.toFixed(1).replace('.', ',')} %`} icon={Percent} tone="red"
          hint={`${formatNumber(data.phishing)} phishing · ${formatNumber(data.legitimo)} legítimos`} />
        <StatCard label="Riesgo alto" value={formatNumber(data.high_risk)} icon={TriangleAlert} tone="amber" hint="P(phishing) ≥ 70 %" />
        <StatCard label="P(phishing) media" value={formatPercent(data.average_phishing_probability)} icon={Gauge} tone="green"
          hint="Promedio de las probabilidades estimadas" />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Card className="min-w-0 lg:col-span-2" title="Evolución de análisis por día" description={`Últimos ${days} días`} icon={Activity}>
          <ActivityChart data={data.by_day} height={280} />
        </Card>
        <Card className="min-w-0" title="Phishing vs. legítimos" description="Total histórico" icon={ChartPie}>
          <DistributionChart phishing={data.phishing} legitimo={data.legitimo} />
        </Card>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Card className="min-w-0" title="Niveles de riesgo" description="Bajo < 30 % ≤ medio < 70 % ≤ alto" icon={ChartColumn}>
          <RiskChart distribution={data.risk_distribution} />
        </Card>
        <Card className="min-w-0 lg:col-span-2" title="Resultados recientes" icon={History} bodyClassName="p-0">
          <AnalysesTable items={data.recent} onView={setSelectedId} compact />
        </Card>
      </div>

      <AnalysisDetailModal analysisId={selectedId} onClose={() => setSelectedId(null)} />
    </>
  )
}
