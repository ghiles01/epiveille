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
