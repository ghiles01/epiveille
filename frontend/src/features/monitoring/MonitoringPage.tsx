import { ApiStatus, DemoNotice } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { useApi } from '../../hooks/useApi'

interface MetricPoint {
  week: string
  model: string
  metric: string
  value: number
  threshold: number
}

export function MonitoringPage() {
  const { data, error, loading } = useApi<MetricPoint[]>('/monitoring')
  return (
    <PagePlaceholder
      title="Surveillance"
      description="Erreur des prévisions semaine après semaine, dérive des données, stabilité des groupes et des règles."
      lot="lot 3"
      endpoints={['GET /api/monitoring']}
      files={['ml-service/src/epiveille_ml/lifecycle/monitoring.py', 'ml-service/src/epiveille_ml/lifecycle/drift.py']}
    >
      <ApiStatus loading={loading} error={error} />
      {data && (
        <>
          <DemoNotice />
          <DataTable
            rows={data}
            rowKey={(p) => `${p.model}-${p.week}`}
            columns={[
              { header: 'Semaine', render: (p) => p.week },
              { header: 'Modèle', render: (p) => p.model },
              { header: 'Mesure', render: (p) => `${p.metric} ${p.value}` },
              { header: 'Seuil', render: (p) => p.threshold },
              {
                header: 'État',
                render: (p) =>
                  p.value > p.threshold ? (
                    <span className="badge badge-todo">Au-dessus du seuil</span>
                  ) : (
                    <span className="badge badge-ok">Normal</span>
                  ),
              },
            ]}
          />
        </>
      )}
    </PagePlaceholder>
  )
}
