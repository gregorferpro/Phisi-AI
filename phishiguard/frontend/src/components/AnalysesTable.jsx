import { Eye, Inbox, Languages, Lock, Trash2 } from 'lucide-react'
import { ResultBadge, RiskBadge } from './ui'
import { formatDateTime, formatPercent, truncate } from '../utils/format'

export default function AnalysesTable({ items, onView, onDelete, compact = false }) {
  return (
    <div className="overflow-x-auto">
      <table className={`w-full text-left text-sm ${compact ? 'min-w-[540px]' : 'min-w-[720px]'}`}>
        <thead>
          <tr className="border-b border-slate-100 text-xs font-medium uppercase tracking-wide text-slate-500 dark:border-cyan-300/10 dark:text-slate-400">
            <th className="px-5 py-3">Fecha</th>
            <th className="px-3 py-3">Remitente / asunto</th>
            <th className="px-3 py-3">Resultado</th>
            <th className="px-3 py-3 text-right">P(phishing)</th>
            {!compact && <th className="px-3 py-3">Riesgo</th>}
            <th className="px-5 py-3 text-right">Acciones</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 dark:divide-cyan-300/10">
          {items.map((item) => (
            <tr key={item.id} className="transition hover:bg-slate-50 dark:hover:bg-cyan-400/5">
              <td className="whitespace-nowrap px-5 py-3 text-slate-500 dark:text-slate-400">{formatDateTime(item.created_at)}</td>
              <td className="max-w-xs px-3 py-3">
                <p className="flex items-center gap-1.5 truncate font-medium text-slate-800 dark:text-slate-100">
                  {item.source === 'gmail' && (
                    <span className="inline-flex shrink-0 items-center gap-1 rounded bg-navy-50 px-1.5 py-0.5 text-[10px] font-semibold text-navy-700 dark:bg-slate-800/60 dark:text-navy-200">
                      <Inbox size={10} /> Gmail
                    </span>
                  )}
                  <span className="truncate">{item.subject || '(sin asunto)'}</span>
                </p>
                <p className="flex items-center gap-1 truncate text-xs text-slate-500 dark:text-slate-400">
                  {truncate(item.sender, 48) || 'remitente no indicado'}
                  {!item.body_stored && (
                    <span title="Cuerpo no almacenado por privacidad" className="shrink-0">
                      <Lock size={11} />
                    </span>
                  )}
                </p>
              </td>
              <td className="px-3 py-3">
                <div className="flex flex-wrap items-center gap-1">
                  <ResultBadge result={item.result} />
                  {item.reliable === false && (
                    <span
                      className="inline-flex items-center gap-1 rounded-md bg-amber-50 px-1.5 py-0.5 text-[10px] font-semibold text-amber-700 ring-1 ring-amber-600/20 ring-inset dark:bg-amber-500/10 dark:text-amber-300"
                      title="El correo no está en inglés: el modelo no es fiable en este idioma"
                    >
                      <Languages size={10} /> Poco fiable
                    </span>
                  )}
                </div>
              </td>
              <td className="px-3 py-3 text-right font-medium tabular-nums text-slate-700 dark:text-slate-200">
                {formatPercent(item.phishing_probability)}
              </td>
              {!compact && <td className="px-3 py-3"><RiskBadge level={item.risk_level} /></td>}
              <td className="whitespace-nowrap px-5 py-3 text-right">
                <button type="button" className="btn-ghost p-1.5" onClick={() => onView(item.id)} title="Ver detalle" aria-label="Ver detalle">
                  <Eye size={16} />
                </button>
                {onDelete && (
                  <button
                    type="button"
                    className="btn-ghost p-1.5 hover:text-rose-600 dark:hover:text-rose-400"
                    onClick={() => onDelete(item)}
                    title="Eliminar"
                    aria-label="Eliminar"
                  >
                    <Trash2 size={16} />
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
