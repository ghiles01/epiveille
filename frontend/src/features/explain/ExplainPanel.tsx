import { useState } from 'react'
import type { FormEvent } from 'react'
import { api } from '../../api/client'
import type { Algorithm, ExplainRequest, ExplainResult } from '../../api/types'
import { ApiStatus } from '../../components/ApiStatus'
import { DynamicParamsForm } from '../../components/forms/DynamicParamsForm'
import { initialDraft, toParamValues } from '../../components/forms/params'
import { describeError, useApi } from '../../hooks/useApi'
import { ExplainResultView } from './ExplainResultView'

/**
 * Explique un modèle entraîné dans l'atelier (T7).
 *
 * Interface -> POST /api/explain (backend) -> POST /explain (ml-service)
 * Les méthodes et leurs réglages viennent du registre (famille « explain »).
 */
export function ExplainPanel({ modelId, family }: { modelId: string; family: string }) {
  const methods = useApi<Algorithm[]>('/algorithms?family=explain')
  return (
    <section className="card result" aria-labelledby="explain-title">
      <h2 id="explain-title">Expliquer ce modèle</h2>
      <p className="muted">
        Pourquoi le modèle prédit ce qu’il prédit, sur les lignes de la partie test (après la recette). Modèle{' '}
        <code>{modelId}</code>.
      </p>
      <ApiStatus loading={methods.loading} error={methods.error} />
      {methods.data && (
        <ExplainForm
          modelId={modelId}
          // Les contrefactuels ne servent qu'en classification.
          methods={methods.data.filter((m) => m.implemented && (family === 'classification' || m.key !== 'dice'))}
        />
      )}
    </section>
  )
}

function ExplainForm({ modelId, methods }: { modelId: string; methods: Algorithm[] }) {
  const [methodKey, setMethodKey] = useState(methods[0]?.key ?? '')
  const [draft, setDraft] = useState(() => initialDraft(methods[0]?.params ?? []))
  const [rows, setRows] = useState('20')
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<ExplainResult | null>(null)

  const method = methods.find((m) => m.key === methodKey)
  if (methods.length === 0) {
    return <p className="muted">Aucune méthode d’explication n’est encore disponible.</p>
  }

  function chooseMethod(key: string) {
    setMethodKey(key)
    setDraft(initialDraft(methods.find((m) => m.key === key)?.params ?? []))
    setResult(null)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!method) return
    const request: ExplainRequest = {
      modelId,
      method: method.key,
      params: toParamValues(method.params, draft),
      rows: Number(rows),
    }
    setRunning(true)
    setError(null)
    setResult(null)
    try {
      setResult(await api<ExplainResult>('/explain', { method: 'POST', body: JSON.stringify(request) }))
    } catch (e) {
      setError(describeError(e))
    } finally {
      setRunning(false)
    }
  }

  return (
    <>
      <form onSubmit={handleSubmit}>
        <div className="form-grid">
          <div className="field">
            <label htmlFor="explain-method">Méthode</label>
            <select
              id="explain-method"
              value={methodKey}
              disabled={running}
              onChange={(e) => chooseMethod(e.target.value)}
            >
              {methods.map((m) => (
                <option key={m.key} value={m.key}>
                  {m.label}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="explain-rows">Lignes de test expliquées</label>
            <select id="explain-rows" value={rows} disabled={running} onChange={(e) => setRows(e.target.value)}>
              <option value="5">5</option>
              <option value="20">20</option>
              <option value="50">50</option>
              <option value="100">100</option>
            </select>
          </div>
        </div>
        {method && (
          <fieldset className="params" disabled={running}>
            <legend>Réglages : {method.label}</legend>
            <p className="muted">{method.description}</p>
            <DynamicParamsForm params={method.params} draft={draft} onChange={setDraft} disabled={running} />
          </fieldset>
        )}
        <div className="actions">
          <button type="submit" disabled={running || !method}>
            {running ? 'Calcul en cours…' : 'Expliquer'}
          </button>
        </div>
        {error && (
          <p className="api-error" role="alert">
            {error}
          </p>
        )}
      </form>
      {result && <ExplainResultView explanation={result} />}
    </>
  )
}
