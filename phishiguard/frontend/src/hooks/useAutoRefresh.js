import { useEffect } from 'react'

/** Vuelve a cargar los datos cada `intervalMs` y al volver a la pestaña (sin recargar la página). */
export function useAutoRefresh(reload, intervalMs = 30000) {
  useEffect(() => {
    const id = setInterval(() => {
      if (document.visibilityState === 'visible') reload()
    }, intervalMs)
    const onVisible = () => document.visibilityState === 'visible' && reload()
    document.addEventListener('visibilitychange', onVisible)
    window.addEventListener('focus', onVisible)
    return () => {
      clearInterval(id)
      document.removeEventListener('visibilitychange', onVisible)
      window.removeEventListener('focus', onVisible)
    }
  }, [reload, intervalMs])
}
