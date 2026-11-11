import type { Algorithm } from '../api/types'
import { useApi } from '../hooks/useApi'
import { ApiStatus } from './ApiStatus'
import { DataTable } from './DataTable'

/** Les algorithmes d'une famille, lus en direct dans le registre de ml-service. */
export function AlgorithmsTable({ family }: { family: string }) {
  const { data, error, loading } = useApi<Algorithm[]>(`/algorithms?family=${family}`)
  return (
    <>
      <ApiStatus loading={loading} error={error} />
      {data && (
        <DataTable
          rows={data}
          rowKey={(algorithm) => algorithm.key}
          columns={[
            { header: 'Méthode', render: (a) => a.label },
            { header: 'Description', render: (a) => a.description },
            {
              header: 'Réglages',
              render: (a) => a.params.map((param) => param.label).join(', ') || '—',
            },
            {
              header: 'État',
              render: (a) =>
                a.implemented ? (
                  <span className="badge badge-ok">Disponible</span>
                ) : (
                  <span className="badge badge-todo">À venir</span>
                ),
            },
          ]}
        />
      )}
    </>
  )
}
