import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router'
import { AlgorithmsTable } from '../../components/AlgorithmsTable'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { ExplainPanel } from './ExplainPanel'

/**
 * Explicabilité (T7). Le plus simple : entraîner un modèle dans « Classification et
 * régression », l'explication s'affiche juste en dessous. Ici, on peut aussi expliquer un
 * modèle déjà enregistré, avec son identifiant (le run MLflow).
 */
export function ExplainPage() {
  const [typed, setTyped] = useState('')
  const [family, setFamily] = useState('classification')
  const [model, setModel] = useState<{ id: string; family: string } | null>(null)

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (typed.trim()) setModel({ id: typed.trim(), family })
  }

  return (
    <PagePlaceholder
      title="Explicabilité"
      description="Pourquoi le modèle donne ce résultat : importance des variables, SHAP, contrefactuels."
      lot="lot 2"
      endpoints={['GET /api/algorithms?family=explain', 'POST /api/explain (fait)']}
      files={['ml-service/src/epiveille_ml/explain/']}
    >
      <p>
        Entraînez un modèle dans <Link to="/training">Classification et régression</Link> : son explication
        s’affiche sous le résultat. Pour un modèle déjà enregistré, donnez son identifiant (run MLflow) :
      </p>
      <form className="card" onSubmit={handleSubmit}>
        <div className="form-grid">
          <div className="field">
            <label htmlFor="explain-model">Identifiant du modèle</label>
            <input id="explain-model" value={typed} onChange={(e) => setTyped(e.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="explain-family">Tâche</label>
            <select id="explain-family" value={family} onChange={(e) => setFamily(e.target.value)}>
              <option value="classification">Classification</option>
              <option value="regression">Régression</option>
            </select>
          </div>
        </div>
        <div className="actions">
          <button type="submit" disabled={!typed.trim()}>
            Charger le modèle
          </button>
        </div>
      </form>
      {model && <ExplainPanel key={model.id} modelId={model.id} family={model.family} />}

      <h2>Méthodes disponibles</h2>
      <AlgorithmsTable family="explain" />
    </PagePlaceholder>
  )
}
