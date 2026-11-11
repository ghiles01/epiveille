import { AlgorithmsTable } from '../../components/AlgorithmsTable'
import { ApiStatus, DemoNotice } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { useApi } from '../../hooks/useApi'

interface Rule {
  id: number
  antecedents: string[]
  consequents: string[]
  support: number
  confidence: number
  lift: number
  judgement: string
}

export function RulesPage() {
  const { data, error, loading } = useApi<Rule[]>('/rules')
  return (
    <PagePlaceholder
      title="Règles d’association"
      description="Les situations qui vont souvent ensemble, celles qui précèdent une hausse, et l’ordre de propagation entre régions."
      lot="lot 4"
      endpoints={['GET /api/rules', 'GET /api/rules/propagation', 'POST /api/rules/{id}/judgement (EXPERT)']}
      files={['ml-service/src/epiveille_ml/ml/rules/']}
    >
      <ApiStatus loading={loading} error={error} />
      {data && (
        <>
          <DemoNotice />
          <DataTable
            rows={data}
            rowKey={(r) => r.id}
            columns={[
              { header: 'Si', render: (r) => r.antecedents.join(' et ') },
              { header: 'Alors', render: (r) => r.consequents.join(' et ') },
              { header: 'Support', render: (r) => r.support },
              { header: 'Confiance', render: (r) => r.confidence },
              { header: 'Lift', render: (r) => r.lift },
              { header: 'Avis de l’expert', render: (r) => r.judgement },
            ]}
          />
        </>
      )}
      <h2>Méthodes disponibles</h2>
      <AlgorithmsTable family="rules" />
    </PagePlaceholder>
  )
}
