import assert from 'node:assert/strict'
import test from 'node:test'
import { initialDraft } from '../src/components/forms/params.ts'
import { buildPreviewRequest, moveStep } from '../src/features/preprocessing/recipe.ts'

const method = {
  key: 'example',
  params: [
    { name: 'columns', type: 'str', defaultValue: '' },
    { name: 'limit', type: 'int', defaultValue: 3 },
    { name: 'factor', type: 'float', defaultValue: 1.5 },
    { name: 'enabled', type: 'bool', defaultValue: false },
  ],
}

test('Une recette vide envoie la version et la limite demandées', () => {
  assert.deepEqual(buildPreviewRequest(1509002834705529, 2, 3, []), {
    datasetId: 1509002834705529, version: 2, rows: 3, recipe: { steps: [] },
  })
})

test('Deux occurrences de la même méthode gardent leurs réglages après déplacement', () => {
  const first = { id: 1, method, draft: initialDraft(method.params) }
  const second = { id: 2, method, draft: { columns: 'âge', limit: '7', factor: '0,5', enabled: true } }
  const original = [first, second]
  const reordered = moveStep(original, 1, -1)
  assert.deepEqual(original, [first, second])
  assert.deepEqual(buildPreviewRequest(12, 1, 20, reordered).recipe.steps, [
    { key: 'example', params: { columns: 'âge', limit: 7, factor: 0.5, enabled: true } },
    { key: 'example', params: { columns: null, limit: 3, factor: 1.5, enabled: false } },
  ])
  assert.deepEqual(moveStep(reordered, 0, 1), original)
})

test('Les déplacements aux extrémités ne modifient pas la recette', () => {
  const steps = [{ id: 1, method, draft: initialDraft(method.params) }]
  assert.deepEqual(moveStep(steps, 0, -1), steps)
  assert.deepEqual(moveStep(steps, 0, 1), steps)
})
