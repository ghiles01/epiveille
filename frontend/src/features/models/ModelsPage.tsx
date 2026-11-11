import { ApiStatus, DemoNotice } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { useApi } from '../../hooks/useApi'

interface ModelSummary {
  name: string
  kind: string
  championVersion: number
  challengerVersion: number | null
  metric: string
  championScore: number
  challengerScore: number | null
}

export function ModelsPage() {
  const { data, error, loading } = useApi<ModelSummary[]>('/models')
  return (
    <PagePlaceholder
      title="Modèles"
      description="Version en service (champion), nouvelle version candidate (challenger), mise en service et retour arrière."
      lot="lot 3"
      endpoints={[
        'GET /api/models',
        'POST /api/models/deploy',
        'POST /api/models/{name}/promote (ADMIN)',
        'POST /api/models/{name}/rollback (ADMIN)',
      ]}
      files={['ml-service/src/epiveille_ml/lifecycle/']}
    >
      <ApiStatus loading={loading} error={error} />
      {data && (
        <>
          <DemoNotice />
          <DataTable
            rows={data}
            rowKey={(m) => m.name}
            columns={[
              { header: 'Modèle', render: (m) => m.name },
              { header: 'Type', render: (m) => m.kind },
              { header: 'Champion', render: (m) => `v${m.championVersion} · ${m.metric} ${m.championScore}` },
              {
                header: 'Challenger',
                render: (m) =>
                  m.challengerVersion ? `v${m.challengerVersion} · ${m.metric} ${m.challengerScore}` : '—',
              },
            ]}
          />
        </>
      )}
    </PagePlaceholder>
  )
}
