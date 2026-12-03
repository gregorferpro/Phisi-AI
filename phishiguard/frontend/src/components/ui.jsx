import { useEffect } from 'react'
import { createPortal } from 'react-dom'
import { ChevronLeft, ChevronRight, CircleAlert, Inbox, LoaderCircle, RefreshCw, X } from 'lucide-react'
import { cn, RESULT_META, RISK_META } from '../utils/format'

export function Card({ title, description, icon: Icon, actions, children, className, bodyClassName }) {
  return (
    <section className={cn('glass animate-fade-in rounded-2xl', className)}>
      {(title || actions) && (
        <header className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 px-5 py-4 dark:border-cyan-300/10">
          <div className="flex items-start gap-3">
            {Icon && (
              <span className="mt-0.5 rounded-lg bg-navy-50 p-2 text-navy-700 dark:bg-transparent dark:p-1 dark:text-cyan-300">
                <Icon size={17} />
              </span>
            )}
            <div>
              <h2 className="text-sm font-semibold text-slate-900 dark:text-base dark:text-white">{title}</h2>
              {description && <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{description}</p>}
            </div>
          </div>
          {actions}
        </header>
      )}
      <div className={cn('p-5', bodyClassName)}>{children}</div>
    </section>
  )
}

export function PageHeader({ title, description, actions }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900 dark:text-3xl dark:font-bold dark:text-white">{title}</h1>
        {description && <p className="mt-1 max-w-3xl text-sm text-slate-500 dark:text-slate-300">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  )
}

// Icono circular con brillo del color de cada indicador
const TONES = {
  navy: 'bg-navy-50 text-navy-700 dark:bg-cyan-400/15 dark:text-cyan-300 dark:ring-1 dark:ring-cyan-300/40 dark:shadow-[0_0_22px_-2px_rgba(34,211,238,0.6)]',
  green: 'bg-emerald-50 text-emerald-600 dark:bg-emerald-400/15 dark:text-emerald-300 dark:ring-1 dark:ring-emerald-300/40 dark:shadow-[0_0_22px_-2px_rgba(16,185,129,0.6)]',
  red: 'bg-rose-50 text-rose-600 dark:bg-rose-500/15 dark:text-rose-300 dark:ring-1 dark:ring-rose-400/40 dark:shadow-[0_0_22px_-2px_rgba(244,63,94,0.6)]',
  amber: 'bg-amber-50 text-amber-600 dark:bg-lime-400/15 dark:text-lime-300 dark:ring-1 dark:ring-lime-300/40 dark:shadow-[0_0_22px_-2px_rgba(163,230,53,0.6)]',
}

export function StatCard({ label, value, icon: Icon, tone = 'navy', hint }) {
  return (
    <div className="glass animate-fade-in flex items-center gap-4 rounded-2xl p-5">
      {Icon && (
        <span className={cn('flex size-12 shrink-0 items-center justify-center rounded-full', TONES[tone])}>
          <Icon size={22} />
        </span>
      )}
      <div className="min-w-0">
        <p className="text-sm font-medium text-slate-500 dark:text-slate-300">{label}</p>
        <p className="text-3xl font-semibold tracking-tight text-slate-900 tabular-nums dark:text-white">{value}</p>
        {hint && <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{hint}</p>}
      </div>
    </div>
  )
}

export function ResultBadge({ result, size = 'sm' }) {
  const meta = RESULT_META[result]
  if (!meta) return null
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-md font-semibold ring-1 ring-inset',
        size === 'lg' ? 'px-3 py-1 text-sm tracking-wide' : 'px-2 py-0.5 text-xs',
        meta.badge,
      )}
    >
      {meta.label}
    </span>
  )
}

export function RiskBadge({ level }) {
  const meta = RISK_META[level]
  if (!meta) return null
  return (
    <span className={cn('inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset', meta.badge)}>
      <span className="size-1.5 rounded-full" style={{ backgroundColor: meta.color }} />
      Riesgo {meta.label.toLowerCase()}
    </span>
  )
}

export function Loading({ label = 'Cargando…', className }) {
  return (
    <div className={cn('flex items-center justify-center gap-2 py-10 text-sm text-slate-500 dark:text-slate-400', className)}>
      <LoaderCircle size={18} className="animate-spin" />
      {label}
    </div>
  )
}

export function EmptyState({ icon: Icon = Inbox, title, description, action }) {
  return (
    <div className="flex flex-col items-center justify-center px-4 py-10 text-center">
      <span className="rounded-full bg-slate-100 p-3 text-slate-400 dark:bg-slate-800/60 dark:text-slate-500">
        <Icon size={22} />
      </span>
      <p className="mt-3 text-sm font-medium text-slate-700 dark:text-slate-200">{title}</p>
      {description && <p className="mt-1 max-w-sm text-xs text-slate-500 dark:text-slate-400">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="flex flex-col items-center justify-center px-4 py-10 text-center">
      <span className="rounded-full bg-rose-50 p-3 text-rose-500 dark:bg-rose-500/10">
        <CircleAlert size={22} />
      </span>
      <p className="mt-3 max-w-md text-sm text-slate-600 dark:text-slate-300">{message}</p>
      {onRetry && (
        <button type="button" onClick={onRetry} className="btn-secondary mt-4">
          <RefreshCw size={14} /> Reintentar
        </button>
      )}
    </div>
  )
}

export function Alert({ tone = 'info', icon: Icon, children, className }) {
  const tones = {
    info: 'border-navy-200 bg-navy-50 text-navy-800 dark:border-cyan-300/15 dark:bg-cyan-400/10 dark:text-navy-100',
    warning: 'border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200',
    error: 'border-rose-200 bg-rose-50 text-rose-800 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-200',
  }
  return (
    <div className={cn('flex gap-3 rounded-lg border px-4 py-3 text-sm', tones[tone], className)}>
      {Icon && <Icon size={18} className="mt-0.5 shrink-0" />}
      <div className="min-w-0">{children}</div>
    </div>
  )
}

export function Modal({ open, onClose, title, children, footer, wide }) {
  useEffect(() => {
    if (!open) return undefined
    const onKey = (event) => event.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, onClose])

  if (!open) return null
  // Portal en <body>: un ancestro con transform (animaciones) rompería position: fixed.
  return createPortal(
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4" role="dialog" aria-modal="true">
      <div className="absolute inset-0 bg-navy-950/60 backdrop-blur-sm" onClick={onClose} />
      <div
        className={cn(
          'animate-fade-in relative flex max-h-[90vh] w-full flex-col rounded-2xl border border-slate-200 bg-white shadow-xl dark:border-cyan-300/20 dark:bg-[#08121f]/95 dark:shadow-[0_0_60px_-20px_rgba(34,211,238,0.5)] dark:backdrop-blur-xl',
          wide ? 'max-w-3xl' : 'max-w-md',
        )}
      >
        <header className="flex items-center justify-between border-b border-slate-100 px-5 py-4 dark:border-cyan-300/10">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-white">{title}</h3>
          <button type="button" onClick={onClose} className="btn-ghost p-1.5" aria-label="Cerrar ventana">
            <X size={16} />
          </button>
        </header>
        <div className="overflow-y-auto p-5">{children}</div>
        {footer && (
          <footer className="flex justify-end gap-2 border-t border-slate-100 px-5 py-3 dark:border-cyan-300/10">{footer}</footer>
        )}
      </div>
    </div>,
    document.body,
  )
}

export function Pagination({ page, pages, total, onChange }) {
  if (!pages) return null
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 px-5 py-3 text-sm dark:border-cyan-300/10">
      <p className="text-slate-500 dark:text-slate-400">
        {total} registro{total === 1 ? '' : 's'} · página {page} de {pages}
      </p>
      <div className="flex gap-2">
        <button type="button" className="btn-secondary px-2.5 py-1.5" disabled={page <= 1} onClick={() => onChange(page - 1)}>
          <ChevronLeft size={16} /> Anterior
        </button>
        <button type="button" className="btn-secondary px-2.5 py-1.5" disabled={page >= pages} onClick={() => onChange(page + 1)}>
          Siguiente <ChevronRight size={16} />
        </button>
      </div>
    </div>
  )
}

export function SegmentedControl({ options, value, onChange }) {
  return (
    <div className="inline-flex rounded-lg border border-slate-200 bg-slate-100 p-1 dark:border-cyan-300/15 dark:bg-slate-950/50">
      {options.map((option) => {
        const Icon = option.icon
        return (
          <button
            key={option.value}
            type="button"
            onClick={() => onChange(option.value)}
            className={cn(
              'inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition',
              value === option.value
                ? 'bg-white text-navy-900 shadow-sm dark:bg-cyan-400/20 dark:text-cyan-100 dark:ring-1 dark:ring-cyan-300/40'
                : 'text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200',
            )}
          >
            {Icon && <Icon size={14} />}
            {option.label}
          </button>
        )
      })}
    </div>
  )
}
