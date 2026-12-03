import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { History, RefreshCw, ScanSearch, Search, SearchX } from 'lucide-react'
import AnalysesTable from '../components/AnalysesTable'
import AnalysisDetailModal from '../components/AnalysisDetailModal'
import ConfirmDeleteModal from '../components/ConfirmDeleteModal'
import { Card, EmptyState, ErrorState, Loading, PageHeader, Pagination } from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { useAutoRefresh } from '../hooks/useAutoRefresh'
import { useDebounce } from '../hooks/useDebounce'
import { useSettings } from '../hooks/useSettings'
import { api, getErrorMessage } from '../services/api'

export default function HistoryPage() {
  const { settings } = useSettings()
  const [searchParams, setSearchParams] = useSearchParams()
  const [search, setSearch] = useState('')
  const [result, setResult] = useState('')
  const [risk, setRisk] = useState('')
  const [source, setSource] = useState('')
  const [page, setPage] = useState(1)
  const [toDelete, setToDelete] = useState(null)
  const debouncedSearch = useDebounce(search.trim())

  const selectedId = searchParams.get('id') ? Number(searchParams.get('id')) : null
  const setSelectedId = (id) => setSearchParams(id ? { id: String(id) } : {})

  useEffect(() => setPage(1), [debouncedSearch, result, risk, source, settings.pageSize])

  const { data, error, loading, reload } = useAsync(
    () =>
      api.listAnalyses({
        page,
        page_size: settings.pageSize,
        search: debouncedSearch || undefined,
        result: result || undefined,
        risk_level: risk || undefined,
        source: source || undefined,
      }),
    [page, settings.pageSize, debouncedSearch, result, risk, source],
  )
  useAutoRefresh(reload)

  const filtering = Boolean(debouncedSearch || result || risk || source)

  const handleDeleted = () => {
    setToDelete(null)
    setSelectedId(null)
    if (data && data.items.length === 1 && page > 1) setPage(page - 1)
    else reload()
  }

  return (
    <>
      <PageHeader
        title="Historial de análisis"
        description="Registros persistentes en SQLite. Busque por remitente, asunto o contenido y filtre por resultado o nivel de riesgo."
      />

      <Card bodyClassName="p-0">
        <div className="flex flex-wrap items-center gap-3 border-b border-slate-100 p-4 dark:border-cyan-300/10">
          <div className="relative min-w-56 flex-1">
            <Search size={16} className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-slate-400" />
            <input
              className="field pl-9"
              placeholder="Buscar en remitente, asunto o contenido…"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              maxLength={200}
            />
          </div>
          <select className="field w-auto" value={result} onChange={(event) => setResult(event.target.value)} aria-label="Filtrar por resultado">
            <option value="">Todos los resultados</option>
            <option value="phishing">Phishing</option>
            <option value="legitimo">Legítimo</option>
          </select>
          <select className="field w-auto" value={risk} onChange={(event) => setRisk(event.target.value)} aria-label="Filtrar por riesgo">
            <option value="">Todos los riesgos</option>
            <option value="alto">Riesgo alto</option>
            <option value="medio">Riesgo medio</option>
            <option value="bajo">Riesgo bajo</option>
          </select>
          <select className="field w-auto" value={source} onChange={(event) => setSource(event.target.value)} aria-label="Filtrar por origen">
            <option value="">Todos los orígenes</option>
            <option value="manual">Análisis manual</option>
            <option value="gmail">Gmail vinculado</option>
          </select>
          <button type="button" className="btn-secondary" onClick={reload} disabled={loading}>
            <RefreshCw size={15} className={loading ? 'animate-spin' : ''} /> Actualizar
          </button>
        </div>

        {loading && !data && <Loading />}
        {error && <ErrorState message={getErrorMessage(error)} onRetry={reload} />}
        {data && data.total === 0 && !error &&
          (filtering ? (
            <EmptyState icon={SearchX} title="Sin coincidencias" description="Ningún análisis cumple los filtros seleccionados." />
          ) : (
            <EmptyState
              icon={History}
              title="El historial está vacío"
              description="Los correos que analice se guardarán aquí automáticamente."
              action={<Link to="/analizar" className="btn-primary"><ScanSearch size={16} /> Analizar correo</Link>}
            />
          ))}
        {data && data.total > 0 && !error && (
          <>
            <AnalysesTable items={data.items} onView={setSelectedId} onDelete={setToDelete} />
            <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
          </>
        )}
      </Card>

      <AnalysisDetailModal analysisId={selectedId} onClose={() => setSelectedId(null)} onDelete={setToDelete} />
      <ConfirmDeleteModal analysis={toDelete} onClose={() => setToDelete(null)} onDeleted={handleDeleted} />
    </>
  )
}
