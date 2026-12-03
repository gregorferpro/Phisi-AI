import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { useTheme } from '../hooks/useTheme'
import { formatNumber, formatShortDate, RESULT_META, RISK_META } from '../utils/format'

function useChartTheme() {
  const { resolvedTheme } = useTheme()
  const dark = resolvedTheme === 'dark'
  return {
    dark,
    grid: dark ? 'rgba(34, 211, 238, 0.12)' : '#e2e8f0',
    axis: dark ? '#94a3b8' : '#64748b',
    tooltip: {
      backgroundColor: dark ? 'rgba(8, 18, 31, 0.95)' : '#ffffff',
      border: `1px solid ${dark ? 'rgba(34, 211, 238, 0.3)' : '#e2e8f0'}`,
      borderRadius: 10,
      fontSize: 12,
      color: dark ? '#f1f5f9' : '#0f172a',
    },
  }
}

const CYAN = '#22d3ee'
const LIME = '#a3e635'

/** Curva de análisis totales por día (diseño «centro de seguridad»). */
export function TrendChart({ data, height = 260 }) {
  const theme = useChartTheme()
  const line = theme.dark ? CYAN : '#0891b2'
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 12, right: 12, left: -18, bottom: 0 }}>
        <defs>
          <linearGradient id="trend-fill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={line} stopOpacity={0.35} />
            <stop offset="100%" stopColor={line} stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke={theme.grid} vertical={false} />
        <XAxis
          dataKey="date"
          tickFormatter={formatShortDate}
          tick={{ fill: theme.axis, fontSize: 11 }}
          tickLine={false}
          axisLine={false}
          minTickGap={18}
        />
        <YAxis allowDecimals={false} tick={{ fill: theme.axis, fontSize: 11 }} tickLine={false} axisLine={false} />
        <Tooltip contentStyle={theme.tooltip} labelFormatter={formatShortDate} cursor={{ stroke: line, strokeOpacity: 0.3 }} />
        <Area
          type="monotone"
          dataKey="total"
          name="Correos analizados"
          stroke={line}
          strokeWidth={2.5}
          fill="url(#trend-fill)"
          dot={{ r: 3.5, fill: line, stroke: line }}
          activeDot={{ r: 6, fill: line, stroke: '#ffffff', strokeWidth: 2 }}
          style={theme.dark ? { filter: 'drop-shadow(0 0 6px rgba(34, 211, 238, 0.7))' } : undefined}
        />
      </AreaChart>
    </ResponsiveContainer>
  )
}

/** Dona de clasificación con leyenda lateral (legítimos en cian, phishing en lima). */
export function ClassificationDonut({ phishing, legitimo, height = 200 }) {
  const theme = useChartTheme()
  const total = phishing + legitimo
  const data = [
    { name: 'Legítimos', value: legitimo, color: theme.dark ? CYAN : '#0891b2' },
    { name: 'Phishing', value: phishing, color: theme.dark ? LIME : '#65a30d' },
  ]
  const pct = (value) => (total ? `${((value / total) * 100).toFixed(1).replace('.', ',')} %` : '0 %')
  return (
    <div className="flex flex-col items-center gap-6 sm:flex-row">
      <div className="relative w-full max-w-[220px] shrink-0">
        <ResponsiveContainer width="100%" height={height}>
          <PieChart>
            <Pie data={data} dataKey="value" nameKey="name" innerRadius="68%" outerRadius="92%" paddingAngle={total ? 3 : 0} stroke="none" cornerRadius={4}>
              {data.map((entry) => (
                <Cell
                  key={entry.name}
                  fill={entry.color}
                  style={theme.dark ? { filter: `drop-shadow(0 0 6px ${entry.color}99)` } : undefined}
                />
              ))}
            </Pie>
            <Tooltip contentStyle={theme.tooltip} />
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
          <span className="text-3xl font-bold tabular-nums text-slate-900 dark:text-white">{formatNumber(total)}</span>
          <span className="text-xs leading-tight text-slate-500 dark:text-slate-400">Correos<br />analizados</span>
        </div>
      </div>
      <ul className="w-full space-y-4">
        {data.map((entry) => (
          <li key={entry.name} className="flex items-center justify-between gap-3 text-sm">
            <span className="flex items-center gap-2 text-slate-600 dark:text-slate-300">
              <span className="size-3 rounded-full" style={{ backgroundColor: entry.color, boxShadow: theme.dark ? `0 0 8px ${entry.color}` : undefined }} />
              {entry.name}
            </span>
            <span className="text-right">
              <strong className="block tabular-nums text-slate-900 dark:text-white">{formatNumber(entry.value)}</strong>
              <span className="text-xs tabular-nums text-slate-500 dark:text-slate-400">{pct(entry.value)}</span>
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}

export function ActivityChart({ data, height = 260 }) {
  const theme = useChartTheme()
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={theme.grid} vertical={false} />
        <XAxis
          dataKey="date"
          tickFormatter={formatShortDate}
          tick={{ fill: theme.axis, fontSize: 11 }}
          tickLine={false}
          axisLine={false}
          minTickGap={18}
        />
        <YAxis allowDecimals={false} tick={{ fill: theme.axis, fontSize: 11 }} tickLine={false} axisLine={false} />
        <Tooltip contentStyle={theme.tooltip} labelFormatter={formatShortDate} />
        <Legend wrapperStyle={{ fontSize: 12 }} />
        <Area
          type="monotone"
          dataKey="legitimo"
          name="Legítimos"
          stackId="1"
          stroke={RESULT_META.legitimo.color}
          fill={RESULT_META.legitimo.color}
          fillOpacity={0.18}
          strokeWidth={2}
        />
        <Area
          type="monotone"
          dataKey="phishing"
          name="Phishing"
          stackId="1"
          stroke={RESULT_META.phishing.color}
          fill={RESULT_META.phishing.color}
          fillOpacity={0.18}
          strokeWidth={2}
        />
      </AreaChart>
    </ResponsiveContainer>
  )
}

export function DistributionChart({ phishing, legitimo, height = 220 }) {
  const theme = useChartTheme()
  const data = [
    { name: 'Phishing', value: phishing, color: RESULT_META.phishing.color },
    { name: 'Legítimos', value: legitimo, color: RESULT_META.legitimo.color },
  ]
  const total = phishing + legitimo
  return (
    <div className="relative">
      <ResponsiveContainer width="100%" height={height}>
        <PieChart>
          <Pie data={data} dataKey="value" nameKey="name" innerRadius="62%" outerRadius="88%" paddingAngle={total ? 2 : 0} stroke="none">
            {data.map((entry) => (
              <Cell key={entry.name} fill={entry.color} />
            ))}
          </Pie>
          <Tooltip contentStyle={theme.tooltip} />
        </PieChart>
      </ResponsiveContainer>
      <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-2xl font-semibold tabular-nums text-slate-900 dark:text-white">{formatNumber(total)}</span>
        <span className="text-xs text-slate-500 dark:text-slate-400">análisis</span>
      </div>
      <div className="mt-2 flex justify-center gap-5 text-xs">
        {data.map((entry) => (
          <span key={entry.name} className="flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
            <span className="size-2.5 rounded-sm" style={{ backgroundColor: entry.color }} />
            {entry.name}: <strong className="tabular-nums">{formatNumber(entry.value)}</strong>
          </span>
        ))}
      </div>
    </div>
  )
}

export function RiskChart({ distribution, height = 220 }) {
  const theme = useChartTheme()
  const data = ['bajo', 'medio', 'alto'].map((level) => ({
    level: RISK_META[level].label,
    value: distribution[level] ?? 0,
    color: RISK_META[level].color,
  }))
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={theme.grid} vertical={false} />
        <XAxis dataKey="level" tick={{ fill: theme.axis, fontSize: 12 }} tickLine={false} axisLine={false} />
        <YAxis allowDecimals={false} tick={{ fill: theme.axis, fontSize: 11 }} tickLine={false} axisLine={false} />
        <Tooltip contentStyle={theme.tooltip} cursor={{ fill: theme.grid, opacity: 0.4 }} />
        <Bar dataKey="value" name="Análisis" radius={[6, 6, 0, 0]} maxBarSize={56}>
          {data.map((entry) => (
            <Cell key={entry.level} fill={entry.color} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}
