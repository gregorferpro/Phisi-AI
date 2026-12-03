import { BadgeCheck, Globe, Link2, Mail, MapPin, Reply, Server, ShieldAlert, ShieldCheck, ShieldQuestion } from 'lucide-react'
import { cn } from '../utils/format'

const VERDICTS = {
  probable_estafa: { icon: ShieldAlert, box: 'bg-rose-50 text-rose-800 ring-rose-600/20 dark:bg-rose-500/10 dark:text-rose-200' },
  sospechoso: { icon: ShieldQuestion, box: 'bg-amber-50 text-amber-800 ring-amber-600/20 dark:bg-amber-500/10 dark:text-amber-200' },
  verificado: { icon: BadgeCheck, box: 'bg-emerald-50 text-emerald-800 ring-emerald-600/20 dark:bg-emerald-500/10 dark:text-emerald-200' },
  sin_senales: { icon: ShieldCheck, box: 'bg-slate-50 text-slate-700 ring-slate-300 dark:bg-slate-800/40 dark:text-slate-200 dark:ring-cyan-300/15' },
}
const SEVERITY = { alta: 'bg-rose-500', media: 'bg-amber-500', baja: 'bg-slate-400' }

// Windows no dibuja emojis de banderas: se muestra el código del país como etiqueta.
function CountryCode({ code }) {
  if (!code) return null
  return (
    <span className="mr-1 inline-flex rounded bg-navy-100 px-1 text-[10px] font-bold text-navy-700 dark:bg-slate-800/60 dark:text-navy-200">
      {code.toUpperCase()}
    </span>
  )
}

function age(days) {
  if (days == null) return 'antigüedad no disponible'
  if (days < 60) return `registrado hace ${days} días`
  if (days < 730) return `registrado hace ${Math.round(days / 30)} meses`
  return `registrado hace ${Math.round(days / 365)} años`
}

function AuthChip({ label, value }) {
  const ok = value === 'pass'
  const bad = ['fail', 'softfail', 'permerror'].includes(value)
  return (
    <span className={cn(
      'inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-semibold ring-1 ring-inset',
      ok && 'bg-emerald-50 text-emerald-700 ring-emerald-600/20 dark:bg-emerald-500/10 dark:text-emerald-300',
      bad && 'bg-rose-50 text-rose-700 ring-rose-600/20 dark:bg-rose-500/10 dark:text-rose-300',
      !ok && !bad && 'bg-slate-100 text-slate-500 ring-slate-300 dark:bg-slate-800/60 dark:text-slate-400 dark:ring-cyan-300/15',
    )}>
      {label} {ok ? '✓' : bad ? '✗' : '–'}
    </span>
  )
}

function Fact({ icon: Icon, label, children }) {
  return (
    <div className="flex gap-3 rounded-lg bg-slate-50 p-3 dark:bg-slate-950/40">
      <Icon size={16} className="mt-0.5 shrink-0 text-navy-500 dark:text-navy-300" />
      <div className="min-w-0 text-sm">
        <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</p>
        <div className="mt-0.5 break-words text-slate-800 dark:text-slate-100">{children}</div>
      </div>
    </div>
  )
}

/** Procedencia del correo y señales de estafa (complementa la predicción del modelo de IA). */
export default function ProvenancePanel({ provenance }) {
  if (!provenance) {
    return <p className="text-sm text-slate-500 dark:text-slate-400">Este análisis es anterior al estudio de procedencia.</p>
  }
  const verdict = VERDICTS[provenance.verdict] ?? VERDICTS.sin_senales
  const VerdictIcon = verdict.icon
  const { sender, authentication: auth, origin } = provenance
  const location = origin?.location

  return (
    <div className="space-y-4">
      <div className={cn('flex items-center gap-3 rounded-xl p-3.5 ring-1 ring-inset', verdict.box)}>
        <VerdictIcon size={26} />
        <div>
          <p className="text-xs font-medium uppercase tracking-wider opacity-80">Análisis de estafa y procedencia</p>
          <p className="font-bold">{provenance.verdict_text}</p>
        </div>
      </div>

      <div className="grid gap-2 sm:grid-cols-2">
        <Fact icon={Mail} label="Remitente">
          {sender?.name && <span className="font-medium">{sender.name} </span>}
          <span className="font-mono text-xs">{sender?.address || 'no indicado'}</span>
          {sender?.domain && <p className="text-xs text-slate-500 dark:text-slate-400">{sender.domain} · {age(sender.domain_age_days)}</p>}
        </Fact>

        <Fact icon={BadgeCheck} label="Verificación del remitente">
          {auth ? (
            <div className="flex flex-wrap gap-1.5">
              <AuthChip label="SPF" value={auth.spf} />
              <AuthChip label="DKIM" value={auth.dkim} />
              <AuthChip label="DMARC" value={auth.dmarc} />
            </div>
          ) : (
            <span className="text-xs text-slate-500 dark:text-slate-400">
              {provenance.headers_available ? 'El correo no incluye resultados de verificación.' : 'Disponible al revisar Gmail o al pegar el correo completo.'}
            </span>
          )}
        </Fact>

        <Fact icon={Server} label="Servidor de origen">
          {origin ? (
            <>
              <span className="font-mono text-xs">{origin.ip}</span>
              {origin.host && <p className="truncate text-xs text-slate-500 dark:text-slate-400">{origin.host}</p>}
            </>
          ) : (
            <span className="text-xs text-slate-500 dark:text-slate-400">
              {provenance.headers_available ? 'No se encontró una IP pública.' : 'Disponible al revisar Gmail o al pegar el correo completo.'}
            </span>
          )}
        </Fact>

        <Fact icon={MapPin} label="Enviado desde">
          {location ? (
            <>
              <span className="font-medium"><CountryCode code={location.country_code} />{[location.city, location.region, location.country].filter(Boolean).join(', ')}</span>
              {location.isp && <p className="text-xs text-slate-500 dark:text-slate-400">Proveedor: {location.isp}</p>}
            </>
          ) : (
            <span className="text-xs text-slate-500 dark:text-slate-400">
              {origin ? (provenance.external_lookups ? 'Ubicación no disponible.' : 'Consulta de ubicación desactivada.') : '—'}
            </span>
          )}
        </Fact>

        {(provenance.reply_to || provenance.return_path) && (
          <Fact icon={Reply} label="Responder a / retorno">
            {provenance.reply_to && <p className="font-mono text-xs">Responder a: {provenance.reply_to}</p>}
            {provenance.return_path && <p className="font-mono text-xs">Retorno: {provenance.return_path}</p>}
          </Fact>
        )}

        {provenance.links?.length > 0 && (
          <Fact icon={Link2} label={`Enlaces (${provenance.links.length})`}>
            <ul className="space-y-0.5">
              {provenance.links.slice(0, 5).map((link) => (
                <li key={link.domain} className="flex flex-wrap items-center gap-1.5 text-xs">
                  <Globe size={11} className="shrink-0 text-slate-400" />
                  <span className="font-mono">{link.domain}</span>
                  {link.imitates && <span className="rounded bg-rose-100 px-1 font-semibold text-rose-700 dark:bg-rose-500/20 dark:text-rose-300">imita a {link.imitates}</span>}
                  {!link.imitates && link.same_as_sender && <span className="text-emerald-600 dark:text-emerald-400">mismo dominio</span>}
                </li>
              ))}
            </ul>
          </Fact>
        )}
      </div>

      {(provenance.signals?.length > 0 || provenance.positives?.length > 0) && (
        <ul className="space-y-1.5 text-sm">
          {provenance.positives?.map((text) => (
            <li key={text} className="flex items-start gap-2 text-emerald-700 dark:text-emerald-300">
              <BadgeCheck size={15} className="mt-0.5 shrink-0" /> {text}
            </li>
          ))}
          {provenance.signals?.map((signal) => (
            <li key={signal.text} className="flex items-start gap-2 text-slate-700 dark:text-slate-300">
              <span className={cn('mt-1.5 size-2 shrink-0 rounded-full', SEVERITY[signal.severity])} title={`Gravedad ${signal.severity}`} />
              {signal.text}
            </li>
          ))}
        </ul>
      )}
      <p className="text-[11px] text-slate-400 dark:text-slate-500">
        Revisión de cabeceras y enlaces del correo. La ubicación es aproximada (ipwho.is) y la antigüedad del dominio
        proviene de RDAP; solo se consultan la IP del servidor y el dominio, nunca el contenido.
      </p>
    </div>
  )
}
