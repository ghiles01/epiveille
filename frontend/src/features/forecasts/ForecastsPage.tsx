import { ApiStatus, DemoNotice } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { useApi } from '../../hooks/useApi'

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

export function ForecastsPage() {
  const { data, error, loading } = useApi<Forecast[]>('/forecasts')
  return (
    <PagePlaceholder
      title="Prévisions"
      description="Niveau prévu des passages aux urgences pour grippe, à 1 et 2 semaines, avec son intervalle."
      lot="lot 3"
      endpoints={['GET /api/forecasts?region=84', 'POST /api/explain', 'GET /api/similar-seasons']}
      files={[
        'ml-service/src/epiveille_ml/ml/forecasting/',
        'backend/src/main/java/fr/epiveille/epidemic/EpidemicController.java',
      ]}
    >
      <ApiStatus loading={loading} error={error} />
      {data && (
        <>
          <DemoNotice />
          <DataTable
            rows={data}
            rowKey={(f) => `${f.regionCode}-${f.week}`}
            columns={[
              { header: 'Région', render: (f) => f.regionName },
              { header: 'Semaine', render: (f) => f.week },
              { header: 'Horizon', render: (f) => `${f.horizonWeeks} sem.` },
              { header: 'Prévision', render: (f) => f.value },
              { header: 'Intervalle 80 %', render: (f) => `${f.lower} – ${f.upper}` },
              { header: 'Phase', render: (f) => f.phase },
              { header: 'Modèle', render: (f) => f.modelVersion },
            ]}
          />
        </>
      )}
    </PagePlaceholder>
  )
}
