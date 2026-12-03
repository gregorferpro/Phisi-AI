import { useState } from 'react'
import { CircleAlert, Fingerprint, LoaderCircle } from 'lucide-react'
import { api, getErrorMessage } from '../services/api'
import { cn } from '../utils/format'

/**
 * Botón de un clic: lleva directamente a la página de Google, donde la persona confirma su identidad
 * con lo que tenga configurado en su cuenta (huella, Face ID, llave de acceso o código) y vuelve vinculada.
 */
export default function ConnectGmailButton({ label = 'Vincular Gmail', className, showHint = true }) {
  const [redirecting, setRedirecting] = useState(false)
  const [error, setError] = useState(null)

  const connect = async () => {
    setRedirecting(true)
    setError(null)
    try {
      window.location.assign(await api.googleStart())
    } catch (err) {
      setError(getErrorMessage(err))
      setRedirecting(false)
    }
  }

  return (
    <div className={cn('space-y-2', className)}>
      <button
        type="button"
        onClick={connect}
        disabled={redirecting}
        className="inline-flex w-full items-center justify-center gap-3 rounded-lg border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-800 shadow-sm transition hover:bg-slate-50 hover:shadow disabled:cursor-wait disabled:opacity-70 dark:border-cyan-300/20"
      >
        {redirecting ? <LoaderCircle size={18} className="animate-spin" /> : <img alt="" src="/google-g.svg" className="size-5" />}
        {redirecting ? 'Abriendo Google…' : label}
      </button>
      {showHint && (
        <p className="flex items-center justify-center gap-1.5 text-center text-xs text-slate-500 dark:text-slate-400">
          <Fingerprint size={14} className="shrink-0" />
          Google le pedirá confirmar que es usted: huella, Face ID o un código, según su cuenta.
        </p>
      )}
      {error && (
        <p className="flex items-start gap-1.5 text-xs text-rose-600 dark:text-rose-400">
          <CircleAlert size={14} className="mt-0.5 shrink-0" /> {error}
        </p>
      )}
    </div>
  )
}
