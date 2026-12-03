import { useEffect } from 'react'
import { createPortal } from 'react-dom'
import { Check, PenLine, X } from 'lucide-react'

/** Confirmación verde y animada de «correo enviado». */
export default function SentSuccessModal({ sent, onClose, onWriteAnother }) {
  useEffect(() => {
    if (!sent) return undefined
    const onKey = (event) => event.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [sent, onClose])

  if (!sent) return null
  return createPortal(
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4" role="dialog" aria-modal="true" aria-label="Correo enviado">
      <div className="absolute inset-0 bg-emerald-950/40 backdrop-blur-sm" onClick={onClose} />
      <div className="sent-pop relative w-full max-w-sm overflow-hidden rounded-2xl bg-white text-center shadow-2xl dark:bg-[#08121f]">
        <button type="button" onClick={onClose} className="absolute top-3 right-3 rounded-md p-1 text-white/80 hover:bg-white/10" aria-label="Cerrar ventana">
          <X size={18} />
        </button>
        <div className="bg-emerald-500 px-6 pt-10 pb-8 text-white">
          <div className="relative mx-auto flex size-20 items-center justify-center">
            <span className="sent-ring absolute inset-0 rounded-full bg-white/30" />
            <span className="sent-icon relative flex size-20 items-center justify-center rounded-full bg-white text-emerald-600 shadow-lg">
              <Check size={44} strokeWidth={3} className="sent-check" />
            </span>
          </div>
          <p className="mt-5 text-2xl font-bold">¡Correo enviado!</p>
          <p className="mt-1 text-sm text-emerald-50">Su mensaje salió correctamente desde su Gmail.</p>
        </div>
        <div className="space-y-1 px-6 py-5 text-sm">
          <p className="text-slate-500 dark:text-slate-400">Para</p>
          <p className="break-words font-medium text-slate-800 dark:text-slate-100">{(sent.to ?? [sent.to_addresses]).join(', ')}</p>
          {sent.cc?.length > 0 && (
            <>
              <p className="pt-2 text-slate-500 dark:text-slate-400">CC</p>
              <p className="break-words font-medium text-slate-800 dark:text-slate-100">{sent.cc.join(', ')}</p>
            </>
          )}
          {sent.subject && (
            <>
              <p className="pt-2 text-slate-500 dark:text-slate-400">Asunto</p>
              <p className="truncate font-medium text-slate-800 dark:text-slate-100" title={sent.subject}>{sent.subject}</p>
            </>
          )}
        </div>
        <div className="flex gap-2 px-6 pb-6">
          <button type="button" className="btn-secondary flex-1" onClick={onWriteAnother}>
            <PenLine size={15} /> Escribir otro
          </button>
          <button type="button" className="btn-primary flex-1" onClick={onClose}>Listo</button>
        </div>
      </div>
    </div>,
    document.body,
  )
}
