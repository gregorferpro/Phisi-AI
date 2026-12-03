export const cn = (...classes) => classes.filter(Boolean).join(' ')

export const RESULT_META = {
  phishing: {
    label: 'PHISHING',
    short: 'Phishing',
    color: '#f43f5e',
    badge: 'bg-rose-50 text-rose-700 ring-rose-600/20 dark:bg-rose-500/10 dark:text-rose-300 dark:ring-rose-400/30',
  },
  legitimo: {
    label: 'LEGÍTIMO',
    short: 'Legítimo',
    color: '#10b981',
    badge: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20 dark:bg-emerald-500/10 dark:text-emerald-300 dark:ring-emerald-400/30',
  },
}

export const RISK_META = {
  bajo: {
    label: 'Bajo',
    color: '#10b981',
    badge: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20 dark:bg-emerald-500/10 dark:text-emerald-300 dark:ring-emerald-400/30',
  },
  medio: {
    label: 'Medio',
    color: '#f59e0b',
    badge: 'bg-amber-50 text-amber-700 ring-amber-600/20 dark:bg-amber-500/10 dark:text-amber-300 dark:ring-amber-400/30',
  },
  alto: {
    label: 'Alto',
    color: '#f43f5e',
    badge: 'bg-rose-50 text-rose-700 ring-rose-600/20 dark:bg-rose-500/10 dark:text-rose-300 dark:ring-rose-400/30',
  },
}

const numberFormat = new Intl.NumberFormat('es-ES')

export const formatNumber = (value) => (value == null ? '—' : numberFormat.format(value))

export function formatPercent(fraction, digits = 1) {
  if (fraction == null || Number.isNaN(fraction)) return '—'
  return `${(fraction * 100).toFixed(digits).replace('.', ',')} %`
}

export function formatDateTime(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleString('es-ES', { dateStyle: 'medium', timeStyle: 'short' })
}

export function formatShortDate(isoDate) {
  const [year, month, day] = isoDate.split('-').map(Number)
  return new Date(year, month - 1, day).toLocaleDateString('es-ES', { day: '2-digit', month: 'short' })
}

export function truncate(text, length = 60) {
  if (!text) return ''
  return text.length > length ? `${text.slice(0, length - 1)}…` : text
}
