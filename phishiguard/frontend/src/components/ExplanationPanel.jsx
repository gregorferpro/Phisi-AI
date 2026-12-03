import { Info, Languages } from 'lucide-react'

const LANGUAGE_NAMES = { es: 'español', otro: 'otro idioma' }

export function UnreliableNotice({ language }) {
  return (
    <div className="flex gap-3 rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-200">
      <Languages size={18} className="mt-0.5 shrink-0" />
      <div>
        <p className="font-semibold">Resultado poco fiable</p>
        <p className="mt-0.5 text-xs leading-relaxed">
          Este correo está en {LANGUAGE_NAMES[language] ?? 'un idioma distinto del inglés'} y el modelo se entrenó con
          correos en inglés, así que tiende a marcar como phishing correos normales en otros idiomas. Revise el
          remitente y no confíe solo en esta predicción.
        </p>
      </div>
    </div>
  )
}

function TermList({ title, terms, tone }) {
  const styles =
    tone === 'red'
      ? 'bg-rose-50 text-rose-700 ring-rose-600/15 dark:bg-rose-500/10 dark:text-rose-300 dark:ring-rose-400/20'
      : 'bg-emerald-50 text-emerald-700 ring-emerald-600/15 dark:bg-emerald-500/10 dark:text-emerald-300 dark:ring-emerald-400/20'
  return (
    <div>
      <p className="mb-2 text-xs font-medium text-slate-500 dark:text-slate-400">{title}</p>
      {terms.length === 0 ? (
        <p className="text-xs text-slate-400 dark:text-slate-500">Ningún término relevante.</p>
      ) : (
        <div className="flex flex-wrap gap-1.5">
          {terms.map((item) => (
            <span key={item.term} className={`inline-flex items-center gap-1.5 rounded-md px-2 py-1 text-xs ring-1 ring-inset ${styles}`}>
              <span className="font-mono">{item.term}</span>
              <span className="tabular-nums opacity-70">{item.weight > 0 ? '+' : ''}{item.weight.toFixed(2)}</span>
            </span>
          ))}
        </div>
      )}
    </div>
  )
}

export default function ExplanationPanel({ explanation, reliable, language }) {
  if (!explanation) return null
  // La fiabilidad del análisis (columna «language») prevalece: los análisis antiguos no la tienen en la explicación.
  const isReliable = reliable ?? explanation.reliable
  return (
    <div className="space-y-4">
      {isReliable === false && <UnreliableNotice language={language ?? explanation.language} />}
      <p className="text-sm leading-relaxed text-slate-700 dark:text-slate-300">{explanation.summary}</p>
      <div className="grid gap-4 sm:grid-cols-2">
        <TermList title="Términos que acercan a phishing" terms={explanation.phishing_terms} tone="red" />
        <TermList title="Términos que acercan a legítimo" terms={explanation.legitimate_terms} tone="green" />
      </div>
      <div className="flex gap-2 rounded-lg bg-slate-50 p-3 text-xs leading-relaxed text-slate-500 dark:bg-slate-950/40 dark:text-slate-400">
        <Info size={14} className="mt-0.5 shrink-0" />
        <p>
          <span className="font-medium text-slate-600 dark:text-slate-300">Método: </span>
          {explanation.method}. {explanation.recognized_terms} términos del correo reconocidos en el vocabulario.{' '}
          {explanation.disclaimer}
        </p>
      </div>
    </div>
  )
}
