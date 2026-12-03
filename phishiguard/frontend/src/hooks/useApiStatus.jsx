import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, getErrorMessage } from '../services/api'

const POLL_INTERVAL_MS = 30000
const ApiStatusContext = createContext(null)

export function ApiStatusProvider({ children }) {
  const [state, setState] = useState({ status: 'checking', health: null, error: null, checkedAt: null })

  const check = useCallback(async () => {
    try {
      const health = await api.health()
      setState({ status: 'online', health, error: null, checkedAt: new Date() })
      return health
    } catch (error) {
      setState({ status: 'offline', health: null, error: getErrorMessage(error), checkedAt: new Date() })
      return null
    }
  }, [])

  useEffect(() => {
    check()
    const id = setInterval(check, POLL_INTERVAL_MS)
    return () => clearInterval(id)
  }, [check])

  const value = useMemo(() => ({ ...state, check }), [state, check])
  return <ApiStatusContext.Provider value={value}>{children}</ApiStatusContext.Provider>
}

export const useApiStatus = () => useContext(ApiStatusContext)
