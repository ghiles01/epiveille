import { ApiStatus, DemoNotice } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { useApi } from '../../hooks/useApi'

interface Alert {
  id: number
  regionCode: string
  week: string
  level: 'INFO' | 'WARNING' | 'ALERT'
  reason: string
  decision: string
}

export function AlertsPage() {
  const { data, error, loading } = useApi<Alert[]>('/alerts')
  return (
    <PagePlaceholder
      title="Alertes"
      description="Alertes préparées par l’agent. Un expert les valide, les rejette ou corrige leur niveau."
      lot="lot 5"
      endpoints={['GET /api/alerts', 'POST /api/alerts/{id}/decision (EXPERT)']}
      files={['backend/src/main/java/fr/epiveille/alert/AlertController.java']}
    >
      <ApiStatus loading={loading} error={error} />
      {data && (
        <>
          <DemoNotice />
          <DataTable
            rows={data}
            rowKey={(a) => a.id}
            columns={[
              { header: 'Région', render: (a) => a.regionCode },
              { header: 'Semaine', render: (a) => a.week },
              { header: 'Niveau', render: (a) => a.level },
              { header: 'Motif', render: (a) => a.reason },
              { header: 'Décision', render: (a) => a.decision },
            ]}
          />
        </>
      )}
    </PagePlaceholder>
  )
}
