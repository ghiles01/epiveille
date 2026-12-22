import type { ChartResult, ColumnProfile } from '../../api/types'

export type Kind = ChartResult['kind']

export const labels: Record<Kind, string> = {
  histogram: 'Histogramme',
  boxplot: 'Boîte à moustaches',
  scatter: 'Nuage de points',
  bar: 'Diagramme en barres',
  timeseries: 'Série temporelle',
  map: 'Carte régionale',
}

export function numericNames(columns: ColumnProfile[]) {
  return columns.filter(c => c.type === 'number').map(c => c.name)
}

/** Les semaines et les codes régionaux peuvent aussi être lus comme des nombres. */
export function axes(columns: ColumnProfile[], kind: Kind, requestedX: string) {
  const numeric = numericNames(columns)
  const preferred = (c: ColumnProfile) => {
    if (kind === 'map') return /^(region|region_code|geo_insee|code_region|région)$/i.test(c.name)
    if (kind === 'timeseries') return c.type === 'date' || /^(week|semaine)$/i.test(c.name)
    return c.type === 'category' || c.type === 'boolean'
  }
  const paired = ['scatter', 'map', 'timeseries'].includes(kind)
  const choices = ['bar', 'map', 'timeseries'].includes(kind)
    ? columns.slice().sort((a, b) => Number(preferred(b)) - Number(preferred(a))).map(c => c.name)
    : numeric
  const horizontal = choices.filter(name => !paired || numeric.some(n => n !== name))
  const x = horizontal.includes(requestedX) ? requestedX : horizontal[0]
  const vertical = paired ? numeric.filter(n => n !== x) : []
  return { horizontal, vertical, x }
}

export function chartPath(id: number, version: number, kind: Kind, x: string, y?: string) {
  const query = new URLSearchParams({ version: String(version), kind, x })
  if (y) query.set('y', y)
  return `/datasets/${id}/charts?${query}`
}
