import assert from 'node:assert/strict'
import { test } from 'node:test'
import { buildFilters, explorationRequest, newRule } from '../src/features/exploration/filters.ts'

function rule(name, type, fields) {
  return { ...newRule(1, { name, type }), ...fields }
}

test('Odissé · la sélection de la semaine et de la classe d’âge conserve les accents', () => {
  const filters = buildFilters([
    rule('semaine', 'category', { values: ['2026-S47'] }),
    rule('sursaud_cl_age_gene', 'category', { operator: 'equals', value: 'Tous âges' }),
  ])
  const request = explorationRequest(filters)
  assert.equal(request.method, 'POST')
  assert.deepEqual(JSON.parse(request.body), { filters: [
    { column: 'semaine', operator: 'in', values: ['2026-S47'] },
    { column: 'sursaud_cl_age_gene', operator: 'equals', value: 'Tous âges' },
  ] })
})

test('Sans filtre, les vues reprennent les routes GET sans corps', () => {
  assert.deepEqual(explorationRequest(buildFilters([])), { method: 'GET' })
})

test('Sentinelles · bornes inclusives, zéro et borne absente', () => {
  assert.deepEqual(buildFilters([
    rule('week', 'number', { min: '202552', max: '202601' }),
    rule('inc100', 'number', { min: '0' }),
    rule('date', 'date', { max: '2026-11-16' }),
  ]), [
    { column: 'week', operator: 'between', min: 202552, max: 202601 },
    { column: 'inc100', operator: 'between', min: 0 },
    { column: 'date', operator: 'between', max: '2026-11-16' },
  ])
})

test('Codes région sur plusieurs lignes, texte littéral et booléen faux', () => {
  assert.deepEqual(buildFilters([
    rule('region', 'text', { operator: 'in', value: '01\r\n02\n' }),
    rule('reglib', 'category', { operator: 'contains', value: 'rhône' }),
    rule('vacciné', 'boolean', { value: 'false' }),
  ]), [
    { column: 'region', operator: 'in', values: ['01', '02'] },
    { column: 'reglib', operator: 'contains', value: 'rhône' },
    { column: 'vacciné', operator: 'equals', value: false },
  ])
})

test('Les règles incomplètes ou inversées bloquent la soumission', () => {
  for (const type of ['text', 'category', 'number', 'date', 'boolean']) {
    assert.throws(() => buildFilters([rule('colonne', type)]), /colonne/)
  }
  assert.throws(() => buildFilters([rule('taux', 'number', { min: '1000', max: '200' })]), /inversées/)
  assert.throws(() => buildFilters([rule('jour', 'date', { min: '2026-02-01', max: '2026-01-01' })]), /inversées/)
})

test('Changer de colonne élimine les valeurs de la règle précédente', () => {
  const initial = rule('region', 'text', { value: '01' })
  const changed = { ...initial, ...newRule(initial.id, { name: 'valeur', type: 'number' }), max: '2.5' }
  assert.deepEqual(buildFilters([changed]), [{ column: 'valeur', operator: 'between', max: 2.5 }])
})
