import { useState } from 'react'
import { Link } from 'react-router'
import { ApiStatus, DemoNotice } from '../../components/ApiStatus'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { Icon } from '../../components/ui/Icon'
import type { IconName } from '../../components/ui/Icon'
import { useApi } from '../../hooks/useApi'

interface Bulletin {
  week: string
  title: string
  summary: string
  highlights: string[]
}

const SHORTCUTS: { to: string; label: string; text: string; icon: IconName }[] = [
  { to: '/forecasts', label: 'Prévisions', text: 'Les deux prochaines semaines, région par région', icon: 'forecast' },
  { to: '/alerts', label: 'Alertes à valider', text: 'Préparées par l’agent, décidées par un expert', icon: 'bell' },
  { to: '/workshop', label: 'Atelier d’analyse', text: 'Explorer, préparer, entraîner, expliquer', icon: 'compass' },
  { to: '/models', label: 'Modèles', text: 'Champion, challenger et historique', icon: 'models' },
]

export function DashboardPage() {
  const { data, error, loading } = useApi<Bulletin>('/bulletins/latest')
  // Calculé une fois à l'ouverture de la page.
  const [{ week, season }] = useState(() => currentWeek(new Date()))

  return (
    <PagePlaceholder
      title="Tableau de bord"
      description="La situation de la semaine : bulletin, prévisions, alertes et état des modèles."
      lot="lots 3 et 5"
      endpoints={['GET /api/bulletins/latest', 'GET /api/forecasts', 'GET /api/alerts']}
      files={['frontend/src/features/dashboard/DashboardPage.tsx']}
    >
      <section className="hero" aria-labelledby="hero-title">
        <div className="hero-text">
          <span className="hero-kicker">
            Semaine {week} · saison {season}
          </span>
          <h2 id="hero-title">Où en est la grippe cette semaine ?</h2>
          <p>Prévisions à une et deux semaines, avec leur incertitude, pour les 13 régions.</p>
          <div className="hero-actions">
            <Link className="button" to="/forecasts">
              Voir les prévisions
            </Link>
            <Link className="button button-light" to="/alerts">
              Alertes
            </Link>
          </div>
        </div>
        <svg className="hero-curve" viewBox="0 0 320 160" aria-hidden="true">
          <path d="M0 140 C60 140 80 132 110 110 C140 88 160 48 200 42" fill="none" stroke="#fff" strokeWidth="6" strokeLinecap="round" />
          <path d="M200 42 C230 37 255 30 285 20" fill="none" stroke="#5eead4" strokeWidth="6" strokeLinecap="round" strokeDasharray="0.1 14" />
          <circle cx="296" cy="16" r="16" fill="none" stroke="#5eead4" strokeOpacity="0.5" strokeWidth="3" />
          <circle cx="296" cy="16" r="8" fill="#5eead4" />
        </svg>
      </section>

      <ApiStatus loading={loading} error={error} />
      {data && (
        <article className="card">
          <DemoNotice />
          <h2>
            {data.title} ({data.week})
          </h2>
          <p>{data.summary}</p>
          <ul>
            {data.highlights.map((highlight) => (
              <li key={highlight}>{highlight}</li>
            ))}
          </ul>
        </article>
      )}

      <h2>Accès rapide</h2>
      <div className="card-grid">
        {SHORTCUTS.map((shortcut) => (
          <Link key={shortcut.to} className="card tile" to={shortcut.to}>
            <span className="tile-icon">
              <Icon name={shortcut.icon} size={22} />
            </span>
            <span className="tile-label">{shortcut.label}</span>
            <span className="tile-text">{shortcut.text}</span>
          </Link>
        ))}
      </div>
    </PagePlaceholder>
  )
}

/** Semaine ISO du jour, et saison grippale (de la semaine 40 à la semaine 15 suivante). */
function currentWeek(today: Date): { week: number; season: string } {
  const day = new Date(Date.UTC(today.getFullYear(), today.getMonth(), today.getDate()))
  const weekday = day.getUTCDay() || 7
  day.setUTCDate(day.getUTCDate() + 4 - weekday)
  const year = day.getUTCFullYear()
  const week = Math.ceil(((day.getTime() - Date.UTC(year, 0, 1)) / 86400000 + 1) / 7)
  const start = week >= 40 ? year : year - 1
  return { week, season: `${start}-${start + 1}` }
}
