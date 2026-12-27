import { useState } from 'react'
import type { ExplainResult } from '../../api/types'

/**
 * Affichage d'une explication. Le contenu de `result` dépend de la méthode ; ses formes sont
 * décrites dans ml-service/src/epiveille_ml/explain/ (shap_explainer.py, importance.py,
 * counterfactuals.py).
 */

type Cell = string | number | boolean | null

interface Ranked {
  feature: string
  meanAbsShap?: number
  importance?: number
}

interface Contribution {
  feature: string
  shap: number
  value: Cell
}

interface ShapRow {
  position: number
  prediction: Cell
  explainedClass: Cell
  baseValue: number
  contributions: Contribution[]
}

interface ShapResult {
  algorithm: string
  output: string
  baseValue: number
  global: Ranked[]
  rows: ShapRow[]
  interactions: { features: [string, string]; meanAbsInteraction: number }[] | null
  note: string | null
}

interface ImportanceResult {
  method: string
  importances: Ranked[]
}

interface Change {
  feature: string
  from: Cell
  to: Cell
}

interface DiceResult {
  rows: {
    position: number
    prediction: Cell
    counterfactuals: { prediction: Cell; distance: number; changes: Change[] }[]
  }[]
  immutable: string[]
  note: string | null
}

const TOP = 15
const decimal = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 3 })

function show(value: Cell): string {
  if (value === null) return '—'
  return typeof value === 'number' ? decimal.format(value) : String(value)
}

export function ExplainResultView({ explanation }: { explanation: ExplainResult }) {
  const result = explanation.result as unknown
  return (
    <div className="explain-result">
      <p className="muted">
        {explanation.rows} ligne{explanation.rows > 1 ? 's' : ''} de test expliquée{explanation.rows > 1 ? 's' : ''},
        modèle <code>{explanation.algorithm}</code>, cible <code>{explanation.target}</code>.
      </p>
      {explanation.method === 'shap' && <ShapView result={result as ShapResult} explanation={explanation} />}
      {explanation.method === 'importance' && <ImportanceView result={result as ImportanceResult} />}
      {explanation.method === 'dice' && <DiceView result={result as DiceResult} explanation={explanation} />}
    </div>
  )
}

/** Barres horizontales, de la plus forte à la plus faible. */
function Bars({ items, valueOf }: { items: Ranked[]; valueOf: (item: Ranked) => number }) {
  const top = items.slice(0, TOP)
  const max = Math.max(...top.map((item) => Math.abs(valueOf(item))), 0)
  return (
    <ul className="bars">
      {top.map((item) => (
        <li key={item.feature}>
          <span className="bar-label">{item.feature}</span>
          <span className="bar-track">
            <span className="bar-fill" style={{ width: `${max > 0 ? (Math.abs(valueOf(item)) / max) * 100 : 0}%` }} />
          </span>
          <span className="bar-value">{decimal.format(valueOf(item))}</span>
        </li>
      ))}
    </ul>
  )
}

function ShapView({ result, explanation }: { result: ShapResult; explanation: ExplainResult }) {
  const [position, setPosition] = useState(0)
  const row = result.rows[position]
  return (
    <>
      <h3>Importance moyenne (SHAP global)</h3>
      <p className="muted">
        Ce qui est expliqué : {result.output}. Calcul : {result.algorithm === 'tree' ? 'TreeSHAP (exact)' : 'par permutation'}
        . Valeur de base moyenne : {decimal.format(result.baseValue)}.
      </p>
      <Bars items={result.global} valueOf={(item) => item.meanAbsShap ?? 0} />

      {row && (
        <>
          <h3>Une prédiction en détail (SHAP local)</h3>
          <div className="field">
            <label htmlFor="shap-row">Ligne de test</label>
            <select id="shap-row" value={position} onChange={(e) => setPosition(Number(e.target.value))}>
              {result.rows.map((r) => (
                <option key={r.position} value={r.position}>
                  Ligne {r.position + 1} : prédit {show(r.prediction)}, réel {show(explanation.actual[r.position] as Cell)}
                </option>
              ))}
            </select>
          </div>
          <p className="muted">
            Départ (valeur de base) : {decimal.format(row.baseValue)}. Chaque variable pousse vers le haut (+) ou vers le
            bas (−).
          </p>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th scope="col">Variable</th>
                  <th scope="col">Valeur</th>
                  <th scope="col">Contribution</th>
                </tr>
              </thead>
              <tbody>
                {row.contributions.map((c) => (
                  <tr key={c.feature}>
                    <th scope="row">{c.feature}</th>
                    <td>{show(c.value)}</td>
                    <td className={c.shap >= 0 ? 'shap-up' : 'shap-down'}>
                      {c.shap >= 0 ? '+' : '−'}
                      {decimal.format(Math.abs(c.shap))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {result.interactions && result.interactions.length > 0 && (
        <>
          <h3>Variables qui agissent ensemble (interactions)</h3>
          <ul className="plain-list">
            {result.interactions.map((pair) => (
              <li key={pair.features.join('|')}>
                {pair.features[0]} × {pair.features[1]} : {decimal.format(pair.meanAbsInteraction)}
              </li>
            ))}
          </ul>
        </>
      )}
      {result.note && <p className="muted">{result.note}</p>}
    </>
  )
}

function ImportanceView({ result }: { result: ImportanceResult }) {
  return (
    <>
      <h3>{result.method === 'permutation' ? 'Importance par permutation' : 'Importance donnée par le modèle'}</h3>
      <p className="muted">
        {result.method === 'permutation'
          ? 'Baisse du score quand on mélange la variable dans la partie test : plus elle est grande, plus la variable compte.'
          : 'Calculée par le modèle pendant l’entraînement (arbres et forêts).'}
      </p>
      <Bars items={result.importances} valueOf={(item) => item.importance ?? 0} />
    </>
  )
}

function DiceView({ result, explanation }: { result: DiceResult; explanation: ExplainResult }) {
  return (
    <>
      <h3>Contrefactuels : que faudrait-il changer ?</h3>
      <p className="muted">
        Pour chaque ligne, les plus petits changements qui donnent une autre classe.
        {result.immutable.length > 0 && ` Variables figées : ${result.immutable.join(', ')}.`}
      </p>
      {result.rows.map((row) => (
        <div key={row.position} className="counterfactual">
          <h4>
            Ligne {row.position + 1} : prédit {show(row.prediction)}, réel {show(explanation.actual[row.position] as Cell)}
          </h4>
          {row.counterfactuals.length === 0 ? (
            <p className="muted">Aucun scénario trouvé.</p>
          ) : (
            <ol>
              {row.counterfactuals.map((scenario, i) => (
                <li key={i}>
                  {scenario.changes.map((c) => `${c.feature} : ${show(c.from)} → ${show(c.to)}`).join(' ; ')}
                  <span className="muted"> donne {show(scenario.prediction)}</span>
                </li>
              ))}
            </ol>
          )}
        </div>
      ))}
      {result.note && <p className="muted">{result.note}</p>}
    </>
  )
}
