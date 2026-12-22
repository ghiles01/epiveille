import { useRef, useState, type FormEvent } from 'react'
import { api } from '../../api/client'
import type { Algorithm, PreviewResult } from '../../api/types'
import { ApiStatus } from '../../components/ApiStatus'
import { DynamicParamsForm } from '../../components/forms/DynamicParamsForm'
import { initialDraft } from '../../components/forms/params'
import { describeError } from '../../hooks/useApi'
import { PreviewComparison } from './PreviewComparison'
import { buildPreviewRequest, choiceLabels, moveStep, type DraftStep } from './recipe'

interface RecipeEditorProps {
  datasetId: number
  version: number
  methods: Algorithm[]
  columns: string[]
}

export function RecipeEditor({ datasetId, version, methods, columns }: RecipeEditorProps) {
  const nextId = useRef(1)
  const [steps, setSteps] = useState<DraftStep[]>([])
  const [key, setKey] = useState('')
  const [rows, setRows] = useState('20')
  const [preview, setPreview] = useState<PreviewResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const selected = methods.find((method) => method.key === key)

  function invalidate() {
    setPreview(null)
    setError(null)
  }

  function changeSteps(updated: DraftStep[]) {
    invalidate()
    setSteps(updated)
  }

  function addStep() {
    if (!selected) return
    changeSteps([...steps, { id: nextId.current++, method: selected, draft: initialDraft(selected.params) }])
    setKey('')
  }

  async function simulate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (loading) return
    invalidate()
    setLoading(true)
    try {
      const request = buildPreviewRequest(datasetId, version, Number(rows), steps)
      setPreview(await api<PreviewResult>('/preprocessing/preview', {
        method: 'POST',
        body: JSON.stringify(request),
      }))
    } catch (reason) {
      setError(describeError(reason))
    } finally {
      setLoading(false)
    }
  }

  return (
    <form className="recipe" onSubmit={simulate}>
      <fieldset className="recipe-editor" disabled={loading}>
        <legend className="recipe-legend">Étapes et réglages</legend>
        <ol className="recipe-list">
          {steps.map(({ id, method, draft }, index) => (
            <li className="card recipe-step" key={id}>
              <div className="workshop-heading">
                <h3><span className="recipe-number">{index + 1}</span> {method.label}</h3>
                <div className="recipe-controls" role="group" aria-label={`Étape ${index + 1}`}>
                  <button type="button" disabled={index === 0}
                    onClick={() => changeSteps(moveStep(steps, index, -1))}>Monter</button>
                  <button type="button" disabled={index === steps.length - 1}
                    onClick={() => changeSteps(moveStep(steps, index, 1))}>Descendre</button>
                  <button type="button" className="recipe-remove"
                    onClick={() => changeSteps(steps.filter((step) => step.id !== id))}>Retirer</button>
                </div>
              </div>
              <p className="muted">{method.description}</p>
              <DynamicParamsForm
                params={method.params}
                draft={draft}
                choiceLabels={choiceLabels}
                columns={columns}
                onChange={(updated) => changeSteps(steps.map((step) =>
                  step.id === id ? { ...step, draft: updated } : step))}
              />
            </li>
          ))}
        </ol>
        <div className="card recipe-add">
          <div className="recipe-row">
            <label className="field">
              Méthode à ajouter
              <select value={key} onChange={(event) => setKey(event.target.value)}>
                <option value="">Choisir parmi {methods.length} méthodes</option>
                {methods.map((method) => <option key={method.key} value={method.key}>{method.label}</option>)}
              </select>
            </label>
            <button type="button" disabled={!selected} onClick={addStep}>Ajouter une étape</button>
          </div>
          <p className="muted">
            {selected?.description || (steps.length
              ? 'Les étapes sont exécutées de haut en bas. Vous pouvez aussi saisir le nom d’une colonne créée précédemment.'
              : 'Ajoutez une première étape ou prévisualisez les données originales.')}
          </p>
        </div>
        <div className="recipe-row recipe-run">
          <label className="field">
            Lignes à afficher (1 à 100)
            <input type="number" min="1" max="100" required value={rows}
              onChange={(event) => { setRows(event.target.value); invalidate() }} />
          </label>
          <button type="submit">{loading ? 'Calcul en cours…' : 'Prévisualiser'}</button>
        </div>
      </fieldset>
      <p className="muted">
        La simulation utilise toutes les lignes. Elle ne modifie pas le jeu d’origine et ne sauvegarde pas la recette.
      </p>
      <div aria-live="polite">
        {error && <ApiStatus loading={false} error={error} />}
        {preview && <PreviewComparison result={preview} />}
      </div>
    </form>
  )
}
