import type { Algorithm, PreviewRequest } from '../../api/types'
import { toParamValues, type ParamsDraft } from '../../components/forms/params.ts'

export interface DraftStep {
  id: number
  method: Algorithm
  draft: ParamsDraft
}

/** Une même méthode peut apparaître plusieurs fois avec des réglages différents. */
export function moveStep(steps: DraftStep[], index: number, direction: -1 | 1) {
  const destination = index + direction
  if (destination < 0 || destination >= steps.length) return steps
  const reordered = steps.slice()
  reordered.splice(destination, 0, ...reordered.splice(index, 1))
  return reordered
}

export function buildPreviewRequest(
  datasetId: number, version: number, rows: number, steps: DraftStep[],
): PreviewRequest {
  return {
    datasetId, version, rows,
    recipe: {
      steps: steps.map(({ method, draft }) => ({
        key: method.key,
        params: toParamValues(method.params, draft),
      })),
    },
  }
}

/** Traductions d'affichage uniquement. Les choix autorisés viennent du registre. */
export const choiceLabels: Record<string, string> = {
  mean: 'Moyenne', median: 'Médiane', most_frequent: 'Valeur la plus fréquente',
  knn: 'K plus proches voisins', ffill: 'Dernière valeur connue',
  standard: 'Standardisation', minmax: 'Min–max', robust: 'Échelle robuste',
  iqr: 'Écart interquartile', zscore: 'Score Z', clip: 'Borner', remove: 'Supprimer', flag: 'Signaler',
  equal_width: 'Largeur égale', equal_frequency: 'Effectif égal', custom: 'Seuils personnalisés',
  classification: 'Classification', regression: 'Régression',
  oversample: 'Suréchantillonnage', undersample: 'Sous-échantillonnage', smote: 'SMOTE',
}
