import { AlgorithmsTable } from '../../components/AlgorithmsTable'
import { ApiStatus, DemoNotice } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { useApi } from '../../hooks/useApi'

interface Cluster {
  id: number
  kind: string
  name: string
  members: string[]
}

export function ClusteringPage() {
  const { data, error, loading } = useApi<Cluster[]>('/clusters?kind=regions')
  return (
    <PagePlaceholder
      title="Clustering"
      description="Groupes de régions, de saisons et de situations, et clustering à la demande sur n’importe quel jeu de données."
      lot="lot 4"
      endpoints={['GET /api/clusters?kind=regions', 'PATCH /api/clusters/{id} (EXPERT)', 'POST /api/analyses']}
      files={['ml-service/src/epiveille_ml/ml/clustering/']}
    >
      <h2>Groupes de régions</h2>
      <ApiStatus loading={loading} error={error} />
      {data && (
        <>
          <DemoNotice />
          <DataTable
            rows={data}
            rowKey={(c) => c.id}
            columns={[
              { header: 'Groupe', render: (c) => c.name },
              { header: 'Régions', render: (c) => c.members.join(', ') },
            ]}
          />
        </>
      )}
      <h2>Méthodes disponibles</h2>
      <AlgorithmsTable family="clustering" />
    </PagePlaceholder>
  )
}
