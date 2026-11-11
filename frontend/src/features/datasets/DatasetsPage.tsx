import { ApiStatus, DemoNotice } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { useApi } from '../../hooks/useApi'

interface Dataset {
  id: number
  name: string
  origin: 'COLLECTED' | 'UPLOADED'
  latestVersion: number
  description: string
}

export function DatasetsPage() {
  const { data, error, loading } = useApi<Dataset[]>('/datasets')
  return (
    <PagePlaceholder
      title="Jeux de données"
      description="Le catalogue : données collectées chaque semaine et fichiers importés, avec leurs versions."
      lot="lot 1"
      endpoints={['GET /api/datasets', 'GET /api/datasets/{id}', 'POST /api/datasets (import)']}
      files={[
        'backend/src/main/java/fr/epiveille/dataset/DatasetController.java',
        'ml-service/src/epiveille_ml/data/',
      ]}
    >
      <ApiStatus loading={loading} error={error} />
      {data && (
        <>
          <DemoNotice />
          <DataTable
            rows={data}
            rowKey={(d) => d.id}
            columns={[
              { header: 'Nom', render: (d) => d.name },
              { header: 'Origine', render: (d) => (d.origin === 'COLLECTED' ? 'Collecte' : 'Import') },
              { header: 'Version', render: (d) => `v${d.latestVersion}` },
              { header: 'Description', render: (d) => d.description },
            ]}
          />
        </>
      )}
    </PagePlaceholder>
  )
}
