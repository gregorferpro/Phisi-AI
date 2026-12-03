import { Link } from 'react-router-dom'
import { BrainCircuit, Lock, Monitor, Moon, Palette, RotateCcw, ShieldCheck, Sun, TriangleAlert } from 'lucide-react'
import MailboxCard from '../components/MailboxCard'
import { Alert, Card, PageHeader, SegmentedControl } from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { useSettings } from '../hooks/useSettings'
import { useTheme } from '../hooks/useTheme'
import { api } from '../services/api'
import { cn } from '../utils/format'

function Row({ title, description, children }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 py-4 first:pt-0 last:border-0 last:pb-0 dark:border-cyan-300/10">
      <div className="max-w-xl">
        <p className="text-sm font-medium text-slate-800 dark:text-slate-100">{title}</p>
        {description && <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{description}</p>}
      </div>
      {children}
    </div>
  )
}

function Toggle({ checked, onChange, label }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      onClick={() => onChange(!checked)}
      className={cn('relative inline-flex h-6 w-11 shrink-0 rounded-full transition', checked ? 'bg-emerald-600' : 'bg-slate-300 dark:bg-slate-700')}
    >
      <span className={cn('absolute top-0.5 left-0.5 size-5 rounded-full bg-white shadow transition-transform', checked && 'translate-x-5')} />
    </button>
  )
}

export default function SettingsPage() {
  const { theme, setTheme } = useTheme()
  const { settings, updateSettings, resetSettings } = useSettings()
  const { data: me } = useAsync(() => api.me(), [])

  return (
    <>
      <PageHeader
        title="Configuración"
        description="Gmail vinculado, apariencia y privacidad."
        actions={
          <button type="button" className="btn-secondary" onClick={() => { resetSettings(); setTheme('system') }}>
            <RotateCcw size={15} /> Restablecer valores
          </button>
        }
      />

      {me?.default_credentials && (
        <Alert tone="warning" icon={TriangleAlert} className="mb-6">
          Está usando las credenciales predeterminadas <strong>admin / admin</strong>. Para cambiarlas, defina
          ADMIN_USERNAME y ADMIN_PASSWORD en backend/.env y reinicie el backend.
        </Alert>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <MailboxCard />

        <Card title="Apariencia" icon={Palette}>
          <Row title="Tema" description="Modo claro, oscuro o según el sistema operativo.">
            <SegmentedControl
              value={theme}
              onChange={setTheme}
              options={[
                { value: 'light', label: 'Claro', icon: Sun },
                { value: 'dark', label: 'Oscuro', icon: Moon },
                { value: 'system', label: 'Sistema', icon: Monitor },
              ]}
            />
          </Row>
        </Card>

        <Card title="Privacidad" icon={Lock}>
          <Row
            title="Guardar el contenido completo de los correos"
            description="Valor inicial de la casilla en «Analizar correo». Si se desactiva, solo se guardan remitente, asunto, resultado y longitud del cuerpo."
          >
            <Toggle checked={settings.storeBody} onChange={(value) => updateSettings({ storeBody: value })} label="Guardar contenido" />
          </Row>
        </Card>

        <Card title="Visualización" icon={ShieldCheck}>
          <Row title="Registros por página en el historial">
            <select className="field w-auto" value={settings.pageSize} onChange={(e) => updateSettings({ pageSize: Number(e.target.value) })}>
              {[10, 20, 50].map((size) => <option key={size} value={size}>{size}</option>)}
            </select>
          </Row>
          <Row title="Rango por defecto en Estadísticas">
            <select className="field w-auto" value={settings.statsDays} onChange={(e) => updateSettings({ statsDays: Number(e.target.value) })}>
              {[7, 30, 90].map((days) => <option key={days} value={days}>{days} días</option>)}
            </select>
          </Row>
        </Card>

        {me?.is_admin && (
          <Card title="Modelo de IA" icon={BrainCircuit}>
            <Row
              title="Métricas y evaluación del modelo"
              description="Precisión, matriz de confusión, comparación de algoritmos y datos del entrenamiento."
            >
              <Link to="/modelo" className="btn-secondary">Ver detalles del modelo</Link>
            </Row>
          </Card>
        )}
      </div>
    </>
  )
}
