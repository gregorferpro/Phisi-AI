import { useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { Loading } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { getErrorMessage } from '../services/api'

/** Vuelta de «Continuar con Google»: el token llega en el fragmento (#) de la URL. */
export default function GoogleAuthCallbackPage() {
  const { loginWithToken } = useAuth()
  const navigate = useNavigate()
  const handled = useRef(false)

  useEffect(() => {
    if (handled.current) return
    handled.current = true
    const params = new URLSearchParams(window.location.hash.slice(1))
    const token = params.get('token')
    const expires = Number(params.get('expires'))
    window.history.replaceState(null, '', window.location.pathname) // borra el token de la barra de direcciones
    if (!token || !expires) {
      navigate('/login?error=' + encodeURIComponent('No se recibió la sesión de Google. Inténtelo de nuevo.'), { replace: true })
      return
    }
    loginWithToken(token, expires)
      .then(() => navigate('/', { replace: true }))
      .catch((error) => navigate('/login?error=' + encodeURIComponent(getErrorMessage(error)), { replace: true }))
  }, [loginWithToken, navigate])

  return <Loading label="Iniciando sesión con Google…" className="min-h-full" />
}
