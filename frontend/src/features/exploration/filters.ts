import type { ColumnProfile, ExplorationFilters } from '../../api/types'

type Operator = ExplorationFilters[number]['operator']

export interface Rule {
  id: number
  column: string
  type: ColumnProfile['type']
  operator: Operator
  value: string
  values: string[]
  min: string
  max: string
}

export function newRule(id: number, { name, type }: ColumnProfile): Rule {
  const operator = type === 'number' || type === 'date' ? 'between' : type === 'category' ? 'in' : 'equals'
  return { id, column: name, type, operator, value: '', values: [], min: '', max: '' }
}

function bound(raw: string, rule: Rule) {
  if (!raw.trim()) return undefined
  if (rule.type === 'date') return raw
  const value = Number(raw.replace(',', '.'))
  if (!Number.isFinite(value)) throw new Error(`Nombre invalide pour « ${rule.column} ».`)
  return value
}

export function buildFilters(rules: Rule[]): ExplorationFilters {
  return rules.map((rule): ExplorationFilters[number] => {
    const { column, operator, value } = rule
    if (operator === 'between') {
      const min = bound(rule.min, rule)
      const max = bound(rule.max, rule)
      if (min === undefined && max === undefined) throw new Error(`Précisez au moins une borne pour « ${column} ».`)
      if (min !== undefined && max !== undefined && min > max) throw new Error(`Les bornes de « ${column} » sont inversées.`)
      return { column, operator, ...(min !== undefined && { min }), ...(max !== undefined && { max }) }
    }
    if (operator === 'in') {
      const values = rule.values.length ? rule.values : value.split(/\r?\n/).filter(line => line.trim())
      if (!values.length) throw new Error(`Choisissez au moins une valeur pour « ${column} ».`)
      return { column, operator, values }
    }
    if (!value.trim()) throw new Error(`Indiquez une valeur pour « ${column} ».`)
    if (rule.type === 'boolean') return { column, operator: 'equals', value: value === 'true' }
    return { column, operator, value }
  })
}

export function explorationRequest(filters: ExplorationFilters): RequestInit {
  return filters.length ? { method: 'POST', body: JSON.stringify({ filters }) } : { method: 'GET' }
}
