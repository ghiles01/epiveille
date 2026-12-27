import { useState } from 'react'
import type { FormEvent } from 'react'
import { api } from '../../api/client'
import type { Algorithm, DemoDataset, SupervisedTask, TrainingRequest, TrainingResult } from '../../api/types'
import { AlgorithmsTable } from '../../components/AlgorithmsTable'
import { ApiStatus } from '../../components/ApiStatus'
import { DynamicParamsForm } from '../../components/forms/DynamicParamsForm'
import { initialDraft, toParamValues } from '../../components/forms/params'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { describeError, useApi } from '../../hooks/useApi'
import { ExplainPanel } from '../explain/ExplainPanel'
import { TrainingResultView } from './TrainingResultView'

/**
 * Entraînement supervisé : l'exemple complet de l'étape 7, de l'interface jusqu'à MLflow.
 *
 * Interface -> POST /api/training (backend) -> POST /training (ml-service) -> MLflow
 */
export function TrainingPage() {
  const [family, setFamily] = useState<SupervisedTask>('classification')
  const algorithms = useApi<Algorithm[]>(`/algorithms?family=${family}`)
  const datasets = useApi<DemoDataset[]>('/training/datasets')

  return (
    <PagePlaceholder
      title="Classification et régression"
      description="Choisir un jeu de données, un algorithme et ses réglages, puis mesurer la qualité du modèle sur des données qu’il n’a jamais vues."
      lot="lot 2"
      endpoints={[
        'GET /api/training/datasets (fait)',
        'POST /api/training (fait, synchrone)',
        'POST /api/explain (fait : SHAP, importance, contrefactuels)',
        'POST /api/analyses : calcul en arrière-plan pour les gros jeux',
        'Jeux importés à la place des jeux de démonstration (lot 1)',
      ]}
      files={[
        'ml-service/src/epiveille_ml/ml/supervised/classifiers.py et regressors.py',
        'ml-service/src/epiveille_ml/explain/ (SHAP, importance, contrefactuels)',
        'ml-service/src/epiveille_ml/ml/supervised/train.py',
        'ml-service/src/epiveille_ml/ml/supervised/evaluation.py (validation croisée)',
        'ml-service/src/epiveille_ml/preprocessing/splitting.py (séparation temporelle)',
      ]}
    >
      <div className="segmented" role="group" aria-label="Type de tâche">
        <button
          type="button"
          aria-pressed={family === 'classification'}
          onClick={() => setFamily('classification')}
        >
          Classification
        </button>
        <button type="button" aria-pressed={family === 'regression'} onClick={() => setFamily('regression')}>
          Régression
        </button>
      </div>

      <ApiStatus
        loading={algorithms.loading || datasets.loading}
        error={algorithms.error ?? datasets.error}
      />
      {algorithms.data && datasets.data && (
        // key : changer de tâche repart d'un formulaire neuf.
        <TrainingForm
          key={family}
          family={family}
          algorithms={algorithms.data}
          datasets={datasets.data.filter((dataset) => dataset.task === family)}
        />
      )}

      <h2>Tous les algorithmes de cette famille</h2>
      <AlgorithmsTable family={family} />
    </PagePlaceholder>
  )
}

interface TrainingFormProps {
  family: SupervisedTask
  algorithms: Algorithm[]
  datasets: DemoDataset[]
}

function TrainingForm({ family, algorithms, datasets }: TrainingFormProps) {
  const available = algorithms.filter((algorithm) => algorithm.implemented)
  const [algorithmKey, setAlgorithmKey] = useState(available[0]?.key ?? '')
  const [draft, setDraft] = useState(() => initialDraft(available[0]?.params ?? []))
  const [datasetRef, setDatasetRef] = useState(datasets[0]?.ref ?? '')
  const [testSize, setTestSize] = useState('0.25')
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<TrainingResult | null>(null)

  const algorithm = available.find((a) => a.key === algorithmKey)
  const dataset = datasets.find((d) => d.ref === datasetRef)

  if (available.length === 0) {
    return <p className="muted">Aucun algorithme de cette famille n’est encore disponible.</p>
  }
  if (datasets.length === 0) {
    return <p className="muted">Aucun jeu de données pour cette tâche.</p>
  }

  function chooseAlgorithm(key: string) {
    setAlgorithmKey(key)
    setDraft(initialDraft(available.find((a) => a.key === key)?.params ?? []))
    setResult(null)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!algorithm || !dataset) return
    const request: TrainingRequest = {
      family,
      algorithm: algorithm.key,
      dataset: dataset.ref,
      target: dataset.target,
      params: toParamValues(algorithm.params, draft),
      testSize: Number(testSize),
    }
    setRunning(true)
    setError(null)
    setResult(null)
    try {
      setResult(await api<TrainingResult>('/training', { method: 'POST', body: JSON.stringify(request) }))
    } catch (e) {
      setError(describeError(e))
    } finally {
      setRunning(false)
    }
  }

  return (
    <>
      <form className="card training-form" onSubmit={handleSubmit}>
        <div className="form-grid">
          <div className="field">
            <label htmlFor="training-dataset">Jeu de données</label>
            <select
              id="training-dataset"
              value={datasetRef}
              disabled={running}
              onChange={(e) => {
                setDatasetRef(e.target.value)
                setResult(null)
              }}
            >
              {datasets.map((d) => (
                <option key={d.ref} value={d.ref}>
                  {d.label}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="training-algorithm">Algorithme</label>
            <select
              id="training-algorithm"
              value={algorithmKey}
              disabled={running}
              onChange={(e) => chooseAlgorithm(e.target.value)}
            >
              {available.map((a) => (
                <option key={a.key} value={a.key}>
                  {a.label}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="training-test-size">Part gardée pour le test</label>
            <select
              id="training-test-size"
              value={testSize}
              disabled={running}
              onChange={(e) => setTestSize(e.target.value)}
            >
              <option value="0.2">20 %</option>
              <option value="0.25">25 %</option>
              <option value="0.3">30 %</option>
            </select>
          </div>
        </div>

        {dataset && (
          <p className="muted">
            {dataset.description} {dataset.rows} lignes, {dataset.columns} variables. Variable à prédire :{' '}
            <code>{dataset.target}</code>. Source : {dataset.source}.
          </p>
        )}

        {algorithm && (
          <fieldset className="params" disabled={running}>
            <legend>Réglages : {algorithm.label}</legend>
            <p className="muted">{algorithm.description}</p>
            <DynamicParamsForm params={algorithm.params} draft={draft} onChange={setDraft} disabled={running} />
          </fieldset>
        )}

        <div className="actions">
          <button type="submit" disabled={running || !algorithm || !dataset}>
            {running ? 'Entraînement en cours…' : 'Entraîner le modèle'}
          </button>
          {available.length < algorithms.length && (
            <span className="muted">
              {available.length} algorithme{available.length > 1 ? 's' : ''} disponible
              {available.length > 1 ? 's' : ''} sur {algorithms.length}, les autres arrivent avec le lot 2.
            </span>
          )}
        </div>
        {error && (
          <p className="api-error" role="alert">
            {error}
          </p>
        )}
      </form>

      {result && (
        <>
          <TrainingResultView result={result} />
          {/* key : un nouvel entraînement repart d'un panneau d'explication neuf. */}
          <ExplainPanel key={result.modelId} modelId={result.modelId} family={family} />
        </>
      )}
    </>
  )
}
