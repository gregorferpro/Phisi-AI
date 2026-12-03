import { formatNumber } from '../utils/format'

const CELLS = [
  { row: 0, col: 0, label: 'Verdaderos negativos', tone: 'good' },
  { row: 0, col: 1, label: 'Falsos positivos', tone: 'bad' },
  { row: 1, col: 0, label: 'Falsos negativos', tone: 'bad' },
  { row: 1, col: 1, label: 'Verdaderos positivos', tone: 'good' },
]

export default function ConfusionMatrix({ matrix }) {
  const max = Math.max(...matrix.flat(), 1)
  return (
    <div className="grid grid-cols-[auto_1fr_1fr] gap-2 text-sm">
      <div />
      <div className="text-center text-xs font-medium text-slate-500 dark:text-slate-400">Predicho: legítimo</div>
      <div className="text-center text-xs font-medium text-slate-500 dark:text-slate-400">Predicho: phishing</div>
      {[0, 1].map((row) => (
        <div key={row} className="contents">
          <div className="flex items-center pr-2 text-xs font-medium text-slate-500 dark:text-slate-400">
            Real: {row === 0 ? 'legítimo' : 'phishing'}
          </div>
          {CELLS.filter((cell) => cell.row === row).map((cell) => {
            const value = matrix[cell.row][cell.col]
            const intensity = 0.12 + (value / max) * 0.6
            const color = cell.tone === 'good' ? `rgba(16,185,129,${intensity})` : `rgba(244,63,94,${Math.max(intensity, 0.18)})`
            return (
              <div key={cell.label} className="rounded-lg p-4 text-center ring-1 ring-black/5 dark:ring-white/5" style={{ backgroundColor: color }}>
                <p className="text-2xl font-semibold tabular-nums text-slate-900 dark:text-white">{formatNumber(value)}</p>
                <p className="mt-0.5 text-xs text-slate-700 dark:text-slate-200">{cell.label}</p>
              </div>
            )
          })}
        </div>
      ))}
    </div>
  )
}
