import { createContext, useContext } from 'react'

/** Permite abrir el asistente de configuración inicial desde cualquier página. */
export const SetupWizardContext = createContext({ openSetup: () => {} })

export const useSetupWizard = () => useContext(SetupWizardContext)
