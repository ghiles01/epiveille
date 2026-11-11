import { AlgorithmsTable } from '../../components/AlgorithmsTable'
import { ApiStatus, DemoNotice } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { useApi } from '../../hooks/useApi'

interface Anomaly {
  regionCode: string
  week: string
  score: number
  indicators: string[]
}

export function AnomaliesPage() {
  const { data, error, loading } = useApi<Anomaly[]>('/anomalies')
  return (
    <PagePlaceholder
      title="Anomalies"
      description="Les semaines inhabituelles : situation sanitaire atypique ou erreur dans les données."
      lot="lot 4"
      endpoints={['GET /api/anomalies', 'POST /api/analyses']}
      files={['ml-service/src/epiveille_ml/ml/anomalies/detectors.py']}
    >
      <ApiStatus loading={loading} error={error} />
      {data && (
        <>
          <DemoNotice />
          <DataTable
            rows={data}
            rowKey={(a) => `${a.regionCode}-${a.week}`}
            columns={[
              { header: 'Région', render: (a) => a.regionCode },
              { header: 'Semaine', render: (a) => a.week },
              { header: 'Score', render: (a) => a.score },
              { header: 'Indicateurs en cause', render: (a) => a.indicators.join(', ') },
            ]}
          />
        </>
      )}
      <h2>Méthodes disponibles</h2>
      <AlgorithmsTable family="anomalies" />
    </PagePlaceholder>
  )
}
