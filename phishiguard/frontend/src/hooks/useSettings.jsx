import { createContext, useContext, useEffect, useMemo, useState } from 'react'

const STORAGE_KEY = 'phishiguard-settings'
export const DEFAULT_SETTINGS = { storeBody: true, pageSize: 10, statsDays: 30 }

const SettingsContext = createContext(null)

function readSettings() {
  try {
    return { ...DEFAULT_SETTINGS, ...JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}') }
  } catch {
    return DEFAULT_SETTINGS
  }
}

export function SettingsProvider({ children }) {
  const [settings, setSettings] = useState(readSettings)

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(settings))
  }, [settings])

  const value = useMemo(
    () => ({
      settings,
      updateSettings: (changes) => setSettings((current) => ({ ...current, ...changes })),
      resetSettings: () => setSettings(DEFAULT_SETTINGS),
    }),
    [settings],
  )
  return <SettingsContext.Provider value={value}>{children}</SettingsContext.Provider>
}

export const useSettings = () => useContext(SettingsContext)
