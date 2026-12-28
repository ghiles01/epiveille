import { useCallback, useEffect, useState } from 'react'
import { api } from '../../api/client'
import type { RegisteredModelVersion } from '../../api/types'
import { ApiStatus } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { useAuth } from '../../auth/AuthContext'
import { describeError } from '../../hooks/useApi'

interface ModelSummary {
  name: string
  kind: string
  championVersion: number | null
  challengerVersion: number | null
  metric: string
  championScore: number | null
  challengerScore: number | null
}

export function ModelsPage() {
  const { user } = useAuth()
  const [data, setData] = useState<ModelSummary[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [promoting, setPromoting] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)

  const loadModels = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setData(await api<ModelSummary[]>('/models'))
    } catch (reason) {
      setError(describeError(reason))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadModels()
  }, [loadModels])

  async function promote(model: ModelSummary) {
    const version = model.challengerVersion
    if (version === null) return
    setPromoting(model.name)
    setActionError(null)
    setMessage(null)
    try {
      const promoted = await api<RegisteredModelVersion>(
        `/models/${encodeURIComponent(model.name)}/promote?version=${version}`,
        { method: 'POST' },
      )
      setMessage(`${promoted.name} v${promoted.version} est maintenant champion.`)
      await loadModels()
    } catch (reason) {
      setActionError(describeError(reason))
    } finally {
      setPromoting(null)
    }
  }

  return (
    <section className="page">
      <header className="page-header">
        <h1>Modèles</h1>
      </header>
      <p className="muted">Versions enregistrées dans MLflow : le champion est en service, le challenger est candidat.</p>
      <ApiStatus loading={loading} error={error} />
      {message && <p role="status">{message}</p>}
      {actionError && (
        <p className="api-error" role="alert">
          {actionError}
        </p>
      )}
      {data && (
        <DataTable
          rows={data}
          rowKey={(model) => model.name}
          columns={[
            { header: 'Modèle', render: (model) => model.name },
            { header: 'Type', render: (model) => model.kind },
            {
              header: 'Champion',
              render: (model) =>
                model.championVersion === null
                  ? '—'
                  : `v${model.championVersion} · ${model.metric} ${model.championScore ?? '—'}`,
            },
            {
              header: 'Challenger',
              render: (model) =>
                model.challengerVersion === null
                  ? '—'
                  : `v${model.challengerVersion} · ${model.metric} ${model.challengerScore ?? '—'}`,
            },
            ...(user?.role === 'ADMIN'
              ? [
                  {
                    header: 'Action',
                    render: (model: ModelSummary) =>
                      model.challengerVersion === null ? (
                        '—'
                      ) : (
                        <button
                          type="button"
                          disabled={promoting === model.name}
                          onClick={() => void promote(model)}
                        >
                          {promoting === model.name ? 'Promotion…' : 'Promouvoir'}
                        </button>
                      ),
                  },
                ]
              : []),
          ]}
        />
      )}
    </section>
  )
}
