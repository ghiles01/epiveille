import { Link } from 'react-router'
import { ApiStatus, DemoNotice } from '../../components/ApiStatus'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { useApi } from '../../hooks/useApi'

interface Bulletin {
  week: string
  title: string
  summary: string
  highlights: string[]
}

export function DashboardPage() {
  const { data, error, loading } = useApi<Bulletin>('/bulletins/latest')
  return (
    <PagePlaceholder
      title="Tableau de bord"
      description="La situation de la semaine : bulletin, prévisions, alertes et état des modèles."
      lot="lots 3 et 5"
      endpoints={['GET /api/bulletins/latest', 'GET /api/forecasts', 'GET /api/alerts']}
      files={['frontend/src/features/dashboard/DashboardPage.tsx']}
    >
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
      <div className="card-grid">
        <Link className="card card-link" to="/forecasts">
          Prévisions
        </Link>
        <Link className="card card-link" to="/alerts">
          Alertes à valider
        </Link>
        <Link className="card card-link" to="/workshop">
          Atelier d’analyse
        </Link>
        <Link className="card card-link" to="/models">
          Modèles
        </Link>
      </div>
    </PagePlaceholder>
  )
}
