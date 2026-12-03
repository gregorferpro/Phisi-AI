import { formatPercent, RISK_META } from '../utils/format'

/** Barra de probabilidad de phishing con las zonas de riesgo y el umbral de decisión. */
export default function ProbabilityMeter({ probability, riskLevel, threshold = 0.5, riskThresholds = { medio: 0.3, alto: 0.7 } }) {
  const color = RISK_META[riskLevel]?.color ?? '#64748b'
  return (
    <div>
      <div className="flex items-baseline justify-between">
        <span className="text-xs font-medium text-slate-500 dark:text-slate-400">Probabilidad estimada de phishing</span>
        <span className="text-2xl font-semibold tabular-nums" style={{ color }}>
          {formatPercent(probability)}
        </span>
      </div>
      <div className="relative mt-2 h-2.5 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800/60">
        <div
          className="h-full rounded-full transition-[width] duration-700 ease-out"
          style={{ width: `${Math.max(probability * 100, 1)}%`, backgroundColor: color }}
        />
        <div className="absolute inset-y-0 w-0.5 bg-navy-900/60 dark:bg-white/70" style={{ left: `${threshold * 100}%` }} />
      </div>
      <div className="relative mt-1.5 h-4 text-[10px] text-slate-400 dark:text-slate-500">
        <span className="absolute left-0">0 %</span>
        <span className="absolute -translate-x-1/2" style={{ left: `${riskThresholds.medio * 100}%` }}>
          {riskThresholds.medio * 100} %
        </span>
        <span className="absolute -translate-x-1/2 font-medium text-slate-500 dark:text-slate-300" style={{ left: `${threshold * 100}%` }}>
          umbral
        </span>
        <span className="absolute -translate-x-1/2" style={{ left: `${riskThresholds.alto * 100}%` }}>
          {riskThresholds.alto * 100} %
        </span>
        <span className="absolute right-0">100 %</span>
      </div>
    </div>
  )
}
