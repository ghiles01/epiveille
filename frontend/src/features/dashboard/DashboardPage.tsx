import { useState } from 'react'
import type { CSSProperties, FormEvent } from 'react'
import { Link, useNavigate } from 'react-router'
import { ApiStatus } from '../../components/ApiStatus'
import { useApi } from '../../hooks/useApi'
import { HeroIllustration } from './HeroIllustration'
import './dashboard.css'

interface Forecast {
  regionCode: string
  regionName: string
  week: string
  horizonWeeks: number
  value: number
  lower: number
  upper: number
  phase: string
  modelVersion: string
}

interface Alert {
  id: number
  regionCode: string
  week: string
  level: 'INFO' | 'WARNING' | 'ALERT'
  reason: string
  decision: 'PENDING' | 'VALIDATED' | 'REJECTED' | 'CORRECTED'
}

interface RegionSummary {
  code: string
  name: string
  phase: string
  next: Forecast | undefined
  later: Forecast | undefined
}

/** Ce que l'on dit d'une phase, en mots simples. */
const PHASES: Record<string, { label: string; headline: string; rank: number }> = {
  peak: { label: 'Au pic', headline: 'Le pic est proche.', rank: 4 },
  rising: { label: 'En hausse', headline: 'La grippe progresse.', rank: 3 },
  epidemic: { label: 'Épidémie', headline: 'L’épidémie est installée.', rank: 3 },
  falling: { label: 'En baisse', headline: 'La grippe recule.', rank: 1 },
  calm: { label: 'Calme', headline: 'La situation est calme.', rank: 0 },
}

const DECISIONS: Record<Alert['decision'], string> = {
  PENDING: 'En attente de vérification',
  VALIDATED: 'Vérifiée par un expert',
  REJECTED: 'Rejetée par un expert',
  CORRECTED: 'Corrigée par un expert',
}

/**
 * Historique de démonstration : il n'y a pas encore de route pour les semaines passées.
 * À remplacer par l'appel à l'API dès qu'elle existe.
 */
const DEMO_HISTORY = [48, 61, 79, 104, 142, 188, 233, 264]

const SUGGESTIONS = ['Quand le pic est-il prévu ?', 'Quelles régions surveiller ?', 'Expliquer la prévision']

export function DashboardPage() {
  const forecasts = useApi<Forecast[]>('/forecasts')
  const alerts = useApi<Alert[]>('/alerts')
  const [chosen, setChosen] = useState<string | null>(null)

  const regions = summarize(forecasts.data ?? [])
  const region = regions.find((r) => r.code === chosen) ?? regions[0]

  return (
    <div className="dash">
      <ApiStatus loading={forecasts.loading} error={forecasts.error} />
      {region && (
        <>
          <Hero region={region} regions={regions} onChoose={setChosen} />
          <HeroIllustration>
            <ForecastCard region={region} />
          </HeroIllustration>
          <KeyFigures region={region} />
          <Essentials regions={regions} alerts={alerts.data ?? []} region={region} />
          <WeeklyChart region={region} />
          <RegionsTable regions={regions} />
        </>
      )}
      <Question />
      <p className="dash-source">
        Données : réseau Sentinelles et Santé publique France. Les prévisions sont des estimations.
      </p>
    </div>
  )
}

function Hero({
  region,
  regions,
  onChoose,
}: {
  region: RegionSummary
  regions: RegionSummary[]
  onChoose: (code: string) => void
}) {
  const later = region.later ?? region.next
  return (
    <section className="dash-hero">
      <label htmlFor="dash-region" className="dash-small">
        Région
      </label>
      <select id="dash-region" value={region.code} onChange={(e) => onChoose(e.target.value)}>
        {regions.map((r) => (
          <option key={r.code} value={r.code}>
            {r.name}
          </option>
        ))}
      </select>
      <h1>{phaseOf(region.phase).headline}</h1>
      {later && region.next && (
        <p className="dash-lead">
          {trendSentence(region.next.value, later.value)}
        </p>
      )}
      {region.next && <p className="dash-small">Prévision pour la semaine {shortWeek(region.next.week)}</p>}
    </section>
  )
}

/** La carte posée sur le dessin : la prévision à deux semaines de la région choisie. */
function ForecastCard({ region }: { region: RegionSummary }) {
  const ahead = region.later ?? region.next
  if (!ahead) return null
  return (
    <div className="dash-illustration-card">
      <span>{region.name} · dans 2 semaines</span>
      <strong>
        {round(ahead.lower)}–{round(ahead.upper)}
      </strong>
      <span>{phaseOf(region.phase).label}</span>
    </div>
  )
}

function KeyFigures({ region }: { region: RegionSummary }) {
  const { next, later } = region
  return (
    <section className="dash-figures" aria-label="Chiffres clés">
      {next && (
        <div>
          <strong>{round(next.value)}</strong>
          <span>passages aux urgences prévus dans 1 semaine</span>
        </div>
      )}
      {next && later && (
        <div>
          <strong className="dash-accent">{percent(next.value, later.value)}</strong>
          <span>d’une semaine à l’autre</span>
        </div>
      )}
      {later && (
        <div>
          <strong>
            {round(later.lower)}–{round(later.upper)}
          </strong>
          <span>attendus dans 2 semaines (fourchette probable)</span>
        </div>
      )}
    </section>
  )
}

function Essentials({ regions, alerts, region }: { regions: RegionSummary[]; alerts: Alert[]; region: RegionSummary }) {
  const rising = regions.filter((r) => phaseOf(r.phase).rank >= 3)
  const alert = alerts.find((a) => a.regionCode === region.code) ?? alerts[0]
  const later = region.later ?? region.next
  return (
    <section className="dash-section">
      <h2>L’essentiel.</h2>
      <div className="dash-cards">
        <div className="dash-card">
          <span className="dash-card-kicker">Situation</span>
          <span className="dash-card-title">
            En hausse dans {rising.length} région{rising.length > 1 ? 's' : ''} sur {regions.length}.
          </span>
          {rising[0] && <span className="dash-muted">La plus touchée : {rising[0].name}.</span>}
        </div>
        <div className="dash-card">
          <span className="dash-card-kicker">Prévision</span>
          <span className="dash-card-title">
            {later ? `Entre ${round(later.lower)} et ${round(later.upper)} dans deux semaines.` : 'Pas encore de prévision.'}
          </span>
          <span className="dash-muted">Mise à jour chaque lundi.</span>
        </div>
        <Link className="dash-card dash-card-link" to="/alerts">
          <span className="dash-card-kicker">Alerte</span>
          <span className="dash-card-title">{alert ? alert.reason : 'Aucune alerte en cours.'}</span>
          {alert && <span className="dash-muted">{DECISIONS[alert.decision]}</span>}
        </Link>
      </div>
    </section>
  )
}

function WeeklyChart({ region }: { region: RegionSummary }) {
  const forecastBars = [region.next, region.later].filter((f): f is Forecast => f !== undefined)
  const max = Math.max(...DEMO_HISTORY, ...forecastBars.map((f) => f.upper), 1)
  const height = (value: number) => `${Math.round((value / max) * 100)}%`
  const last = DEMO_HISTORY.length - 1

  return (
    <section className="dash-section">
      <div className="dash-section-head">
        <h2>Semaine après semaine.</h2>
        <span className="dash-muted">Passages aux urgences pour grippe</span>
      </div>
      <div
        className="dash-chart"
        role="img"
        aria-label={`Évolution sur ${DEMO_HISTORY.length} semaines, puis prévision sur ${forecastBars.length} semaines`}
      >
        {DEMO_HISTORY.map((value, i) => (
          <div key={`h${i}`} className="dash-col">
            <span className={i === last ? 'dash-value dash-now' : 'dash-value'}>{value}</span>
            <div className={i === last ? 'dash-bar dash-bar-now' : 'dash-bar'} style={{ height: height(value) }} />
            <span className="dash-week">{i === last ? 'Cette sem.' : `S-${last - i}`}</span>
          </div>
        ))}
        {forecastBars.map((f) => (
          <div key={f.week} className="dash-col">
            <span className="dash-value">
              {round(f.lower)}–{round(f.upper)}
            </span>
            <div className="dash-bar dash-bar-forecast" style={{ height: height(f.value) }} />
            <span className="dash-week">{shortWeek(f.week)}</span>
          </div>
        ))}
      </div>
      <div className="dash-legend">
        <span>
          <i className="dash-key dash-key-now" />
          Cette semaine
        </span>
        <span>
          <i className="dash-key" />
          Semaines passées (démonstration)
        </span>
        <span>
          <i className="dash-key dash-key-forecast" />
          Prévision
        </span>
      </div>
    </section>
  )
}

function RegionsTable({ regions }: { regions: RegionSummary[] }) {
  const sorted = [...regions].sort((a, b) => phaseOf(b.phase).rank - phaseOf(a.phase).rank)
  return (
    <section className="dash-section">
      <h2>Par région.</h2>
      <div className="dash-table-wrap">
        <table className="dash-table">
          <thead>
            <tr>
              <th scope="col">Région</th>
              <th scope="col">Tendance</th>
              <th scope="col" className="dash-num">
                Dans 1 semaine
              </th>
              <th scope="col" className="dash-num">
                Dans 2 semaines
              </th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((r) => (
              <tr key={r.code}>
                <th scope="row">{r.name}</th>
                <td>
                  <span className="dash-level">
                    <span className="dash-gauge" style={{ '--fill': `${(phaseOf(r.phase).rank + 1) * 20}%` } as CSSProperties} />
                    {phaseOf(r.phase).label}
                  </span>
                </td>
                <td className="dash-num">{r.next ? round(r.next.value) : '—'}</td>
                <td className="dash-num">{r.later ? `${round(r.later.lower)}–${round(r.later.upper)}` : '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

function Question() {
  const navigate = useNavigate()
  const [question, setQuestion] = useState('')

  function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    navigate('/assistant', { state: { question } })
  }

  return (
    <section className="dash-section dash-question">
      <h2>Une question ?</h2>
      <p className="dash-muted">Posez-la simplement. L’assistant répond avec les chiffres de la semaine.</p>
      <form onSubmit={ask}>
        <label htmlFor="dash-q" className="dash-sr">
          Votre question
        </label>
        <input
          id="dash-q"
          placeholder="Quand le pic est-il prévu ?"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button type="submit" aria-label="Envoyer la question">
          ↑
        </button>
      </form>
      <div className="dash-suggestions">
        {SUGGESTIONS.map((s) => (
          <button key={s} type="button" onClick={() => navigate('/assistant', { state: { question: s } })}>
            {s}
          </button>
        ))}
      </div>
    </section>
  )
}

/** Une ligne par région : sa prévision à 1 semaine et à 2 semaines. */
function summarize(forecasts: Forecast[]): RegionSummary[] {
  const byRegion = new Map<string, RegionSummary>()
  for (const f of forecasts) {
    const r = byRegion.get(f.regionCode) ?? { code: f.regionCode, name: f.regionName, phase: f.phase, next: undefined, later: undefined }
    if (f.horizonWeeks === 1) r.next = f
    if (f.horizonWeeks === 2) {
      r.later = f
      r.phase = f.phase
    }
    byRegion.set(f.regionCode, r)
  }
  return [...byRegion.values()].sort((a, b) => phaseOf(b.phase).rank - phaseOf(a.phase).rank)
}

function phaseOf(phase: string) {
  return PHASES[phase] ?? { label: phase, headline: 'La situation de la semaine.', rank: 2 }
}

function trendSentence(now: number, later: number): string {
  if (later > now * 1.05) return 'La hausse devrait continuer la semaine suivante.'
  if (later < now * 0.95) return 'La baisse devrait continuer la semaine suivante.'
  return 'Le niveau devrait rester stable la semaine suivante.'
}

function percent(from: number, to: number): string {
  if (from === 0) return '—'
  const change = Math.round(((to - from) / from) * 100)
  return `${change > 0 ? '+' : ''}${change} %`
}

const round = (value: number) => Math.round(value).toLocaleString('fr-FR')

/** « 2026-S46 » devient « S46 ». */
const shortWeek = (week: string) => week.split('-').pop() ?? week
