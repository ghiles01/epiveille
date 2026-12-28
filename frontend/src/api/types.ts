/**
 * Types des réponses de l'API.
 *
 * Les types des données calculées par ml-service sont générés depuis le contrat
 * contracts/ml-service.openapi.json (fichier generated/ml-service.ts, à ne pas modifier).
 * Le backend relaie ces données sans les changer : son test MlServiceContractTest le vérifie.
 *
 * Après un changement du contrat, régénérer : docker compose exec frontend npm run gen:api
 */

import type { components } from './generated/ml-service'

type MlSchemas = components['schemas']

/** Un algorithme du registre (GET /api/algorithms). */
export type Algorithm = MlSchemas['AlgorithmOut']

/** Un réglage d'algorithme, affiché comme un champ de formulaire. */
export type AlgorithmParam = MlSchemas['ParamOut']

/** Jeu de démonstration (GET /api/training/datasets). */
export type DemoDataset = MlSchemas['DemoDatasetOut']

/** Résumé d'un jeu de données importé (POST /api/datasets). */
export type DatasetSummary = MlSchemas['DatasetSummaryOut']

/** Profil et statistiques d'une version du jeu de données. */
export type ExplorationFilters = MlSchemas['FilterRequest']['filters']
export type ProfileResult = MlSchemas['ProfileOut']
export type ColumnProfile = MlSchemas['ColumnProfileOut']
export type NumericStatistics = MlSchemas['NumericStatisticsOut']
export type CategoricalStatistics = MlSchemas['CategoricalStatisticsOut']
export type ChartResult = MlSchemas['ChartOut']
export type CorrelationMatrix = MlSchemas['CorrelationMatrixOut']
export type TargetCorrelations = MlSchemas['TargetCorrelationsOut']

/** Simulation d'une recette (POST /api/preprocessing/preview). */
export type PreviewRequest = MlSchemas['PreviewRequest']
export type PreviewResult = MlSchemas['PreviewOut']
export type PreviewTable = MlSchemas['PreviewTableOut']

/** Demande d'entraînement (POST /api/training). requestedBy est rempli par le backend. */
export type TrainingRequest = Omit<MlSchemas['TrainingRequest'], 'requestedBy'>

/** Résultat d'un entraînement, mesuré sur la partie test. */
export type TrainingResult = MlSchemas['TrainingResult']

export type FeatureImportance = MlSchemas['FeatureImportanceOut']

/** Détails d'une version MLflow après sa promotion au rang de champion. */
export interface RegisteredModelVersion {
  name: string
  version: number
  runId: string
  source: string
  status: string
  aliases: Record<string, string>
  metrics: Record<string, number>
  tags: Record<string, string>
}

/** Explication d'un modèle de l'atelier (T7). result dépend de la méthode : voir explain/. */
export type ExplainRequest = MlSchemas['ExplainRequest']
export type ExplainResult = MlSchemas['ExplainResult']

export type SupervisedTask = TrainingRequest['family']

/** Valeur d'un réglage envoyée au serveur (null : valeur par défaut). */
export type ParamValue = number | string | boolean | null
