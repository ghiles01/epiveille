/**
 * Types des réponses de l'API.
 *
 * À l'étape 8, ce fichier sera remplacé par des types générés automatiquement depuis
 * contracts/backend.openapi.json. En attendant, ils sont écrits à la main.
 */

export interface AlgorithmParam {
  name: string
  type: 'int' | 'float' | 'str' | 'bool' | 'choice'
  defaultValue: unknown
  label: string
  min: number | null
  max: number | null
  choices: string[]
  help: string
}

export interface Algorithm {
  family: string
  key: string
  label: string
  description: string
  params: AlgorithmParam[]
  implemented: boolean
}

export type SupervisedTask = 'classification' | 'regression'

/** Jeu de démonstration (GET /api/training/datasets). */
export interface DemoDataset {
  ref: string
  label: string
  task: SupervisedTask
  target: string
  description: string
  source: string
  rows: number
  columns: number
}

/** Demande d'entraînement (POST /api/training). */
export interface TrainingRequest {
  family: SupervisedTask
  algorithm: string
  dataset: string
  target: string
  params: Record<string, ParamValue>
  testSize: number
}

export type ParamValue = number | string | boolean | null

export interface FeatureImportance {
  feature: string
  importance: number
}

/** Résultat d'un entraînement, mesuré sur la partie test. */
export interface TrainingResult {
  runId: string | null
  experiment: string
  trackingWarning: string | null
  family: SupervisedTask
  algorithm: string
  dataset: string
  target: string
  trainRows: number
  testRows: number
  metrics: Record<string, number>
  labels: string[]
  /** confusionMatrix[réelle][prédite], dans l'ordre de labels. */
  confusionMatrix: number[][]
  featureImportances: FeatureImportance[]
  durationSeconds: number
}
