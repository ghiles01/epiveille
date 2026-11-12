import type { AlgorithmParam, ParamValue } from '../../api/types'

/**
 * Saisie des réglages : gardés en texte pendant la frappe (draft), puis convertis par
 * toParamValues au moment de l'envoi.
 */

export type ParamsDraft = Record<string, string | boolean>

/** Valeurs de départ : les valeurs par défaut du registre. */
export function initialDraft(params: AlgorithmParam[]): ParamsDraft {
  const draft: ParamsDraft = {}
  for (const param of params) {
    if (param.type === 'bool') {
      draft[param.name] = param.defaultValue === true
    } else {
      draft[param.name] = param.defaultValue === null || param.defaultValue === undefined ? '' : String(param.defaultValue)
    }
  }
  return draft
}

/** Convertit la saisie en valeurs à envoyer. Un champ vide vaut null (valeur par défaut). */
export function toParamValues(params: AlgorithmParam[], draft: ParamsDraft): Record<string, ParamValue> {
  const values: Record<string, ParamValue> = {}
  for (const param of params) {
    const raw = draft[param.name]
    if (typeof raw === 'boolean') {
      values[param.name] = raw
    } else if (raw === undefined || raw.trim() === '') {
      values[param.name] = null
    } else if (param.type === 'int' || param.type === 'float') {
      // Le serveur vérifie les bornes et refuse une valeur invalide avec un message clair.
      const number = Number(raw.replace(',', '.'))
      values[param.name] = Number.isNaN(number) ? raw : number
    } else {
      values[param.name] = raw
    }
  }
  return values
}
