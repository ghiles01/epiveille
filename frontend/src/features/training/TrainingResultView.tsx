import type { TrainingResult } from '../../api/types'

interface MetricInfo {
  label: string
  help: string
  percent: boolean
}

/** Libellés des mesures renvoyées par ml-service (ml/supervised/evaluation.py). */
const METRICS: Record<string, MetricInfo> = {
  accuracy: { label: 'Exactitude', help: 'Part des prédictions justes.', percent: true },
  precision: {
    label: 'Précision',
    help: 'Parmi les cas prédits dans une classe, part de justes (moyenne des classes).',
    percent: true,
  },
  recall: {
    label: 'Rappel',
    help: 'Parmi les cas réels d’une classe, part retrouvée (moyenne des classes).',
    percent: true,
  },
  f1: { label: 'F1', help: 'Compromis entre précision et rappel.', percent: true },
  roc_auc: { label: 'AUC ROC', help: '1 : séparation parfaite. 0,5 : pas mieux que le hasard.', percent: false },
  mae: { label: 'Erreur absolue moyenne', help: 'Écart moyen, dans l’unité de la cible.', percent: false },
  rmse: { label: 'RMSE', help: 'Comme l’erreur moyenne, en pénalisant les grosses erreurs.', percent: false },
  r2: { label: 'R²', help: 'Part de la variation expliquée. 1 : parfait. 0 : pas mieux que la moyenne.', percent: false },
}

const decimal = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 3 })
const percent = new Intl.NumberFormat('fr-FR', { style: 'percent', maximumFractionDigits: 1 })

export function TrainingResultView({ result }: { result: TrainingResult }) {
  const maxImportance = Math.max(...result.featureImportances.map((f) => f.importance), 0)

  return (
    <section className="card result" aria-labelledby="result-title">
      <h2 id="result-title">Résultat sur la partie test</h2>
      <p className="muted">
        Entraîné sur {result.trainRows} lignes, mesuré sur {result.testRows} lignes jamais vues par le modèle, en{' '}
        {decimal.format(result.durationSeconds)} s.
      </p>

      <div className="metrics">
        {Object.entries(result.metrics).map(([name, value]) => {
          const info = METRICS[name] ?? { label: name, help: '', percent: false }
          return (
            <div key={name} className="metric" title={info.help}>
              <span className="metric-value">{info.percent ? percent.format(value) : decimal.format(value)}</span>
              <span className="metric-label">{info.label}</span>
              {info.help && <span className="metric-help">{info.help}</span>}
            </div>
          )
        })}
      </div>

      {result.confusionMatrix.length > 0 && (
        <>
          <h3>Matrice de confusion</h3>
          <div className="table-wrap">
            <table className="table confusion">
              <caption className="muted">Lignes : classe réelle. Colonnes : classe prédite.</caption>
              <thead>
                <tr>
                  <th scope="col">Réel \ Prédit</th>
                  {result.labels.map((label) => (
                    <th key={label} scope="col">
                      {label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.confusionMatrix.map((row, i) => (
                  <tr key={result.labels[i]}>
                    <th scope="row">{result.labels[i]}</th>
                    {row.map((count, j) => (
                      <td key={result.labels[j]} className={i === j ? 'confusion-hit' : undefined}>
                        {count}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {result.featureImportances.length > 0 && (
        <>
          <h3>Variables les plus utiles au modèle</h3>
          <ul className="bars">
            {result.featureImportances.map((item) => (
              <li key={item.feature}>
                <span className="bar-label">{item.feature}</span>
                <span className="bar-track">
                  <span
                    className="bar-fill"
                    style={{ width: `${maxImportance > 0 ? (item.importance / maxImportance) * 100 : 0}%` }}
                  />
                </span>
                <span className="bar-value">{percent.format(item.importance)}</span>
              </li>
            ))}
          </ul>
        </>
      )}

      {result.runId ? (
        <p className="muted">
          Enregistré dans MLflow, expérience <code>{result.experiment}</code>, run <code>{result.runId}</code>.
        </p>
      ) : (
        <p className="demo-notice">{result.trackingWarning}</p>
      )}
    </section>
  )
}
