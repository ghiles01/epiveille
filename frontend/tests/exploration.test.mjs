import assert from 'node:assert/strict'
import test from 'node:test'
import { axes, chartPath, numericNames } from '../src/features/exploration/chartOptions.ts'

const columns = [
  { name: 'date_complet', type: 'date' },
  { name: 'semaine', type: 'category' },
  { name: 'région', type: 'text' },
  { name: 'taux', type: 'number' },
  { name: 'actes', type: 'number' },
]

test('Les graphiques univariés ne transmettent pas de deuxième axe', () => {
  for (const kind of ['histogram', 'boxplot']) {
    assert.deepEqual(axes(columns, kind, 'semaine'), {
      horizontal: ['taux', 'actes'], vertical: [], x: 'taux',
    })
  }
  assert.equal(axes(columns, 'bar', '').x, 'semaine')
  assert.equal(chartPath(12, 3, 'bar', 'âge & sexe'), '/datasets/12/charts?version=3&kind=bar&x=%C3%A2ge+%26+sexe')
})

test('Un nuage de points exige deux axes numériques distincts', () => {
  assert.deepEqual(numericNames(columns), ['taux', 'actes'])
  assert.deepEqual(axes(columns, 'scatter', 'actes').vertical, ['taux'])
  assert.equal(axes(columns.slice(0, 4), 'scatter', '').x, undefined)
  assert.equal(axes(columns.slice(0, 3), 'histogram', '').x, undefined)
})

test('Les dates, semaines et codes régionaux sont sélectionnables', () => {
  assert.equal(axes(columns, 'timeseries', '').x, 'date_complet')
  assert.equal(axes(columns, 'timeseries', 'semaine').x, 'semaine')
  assert.equal(axes(columns, 'map', '').x, 'région')
  const numericWeek = [{ name: 'week', type: 'number' }, { name: 'value', type: 'number' }]
  assert.deepEqual(axes(numericWeek, 'timeseries', '').vertical, ['value'])
  assert.equal(chartPath(42, 2, 'timeseries', 'week', 'value'), '/datasets/42/charts?version=2&kind=timeseries&x=week&y=value')
})
