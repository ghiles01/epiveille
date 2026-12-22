import assert from 'node:assert/strict'
import { after, test } from 'node:test'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { createServer } from 'vite'

// Vite transforme les fichiers TSX comme dans l'application, sans ouvrir de port.
const server = await createServer({
  server: { middlewareMode: true, hmr: false, watch: null },
  optimizeDeps: { noDiscovery: true },
  cacheDir: 'node_modules/.vite-tests',
})
after(() => server.close())
const { Plot } = await server.ssrLoadModule('/src/features/exploration/Plot.tsx')
const { Heatmap } = await server.ssrLoadModule('/src/features/exploration/Visualizations.tsx')

for (const method of ['pearson', 'spearman']) {
  test(`Matrice de ${method} · signes, zéro, valeurs indéfinies et effectifs`, () => {
    const data = {
      method,
      columns: ['cible', 'inverse', 'indépendante', 'constante'],
      matrix: [[1, -1, 0, null], [-1, 1, 0, null], [0, 0, 1, null], [null, null, null, null]],
      counts: [[7, 7, 5, 7], [7, 7, 5, 7], [5, 5, 5, 5], [7, 7, 5, 7]],
    }
    const html = renderToStaticMarkup(createElement(Heatmap, { data }))
    assert.match(html, new RegExp(method, 'i'))
    assert.match(html, /var\(--negative\) 100%[^>]*><strong>-1</)
    assert.match(html, /var\(--positive\) 100%[^>]*><strong>1</)
    assert.match(html, /var\(--positive\) 0%[^>]*><strong>0<\/strong><small>n = 5</)
    assert.equal(html.match(/<td class="undefined-correlation"><strong>—/g).length, 7)
    assert.match(html, /−1<\/span><span>−0,5<\/span><span>0<\/span><span>\+0,5<\/span><span>\+1</)
  })
}

function render(kind, data) {
  const html = renderToStaticMarkup(createElement(Plot, { chart: { kind, x: 'x', y: 'y', data } }))
  assert.doesNotMatch(html, /NaN|Infinity|undefined/)
  return html
}

test('Histogramme, boîte constante et point isolé restent traçables', () => {
  assert.match(render('histogram', [{ lower: 0, upper: 1, count: 13 }]), /13 observations/)
  assert.match(render('boxplot', {
    lowerWhisker: 2, upperWhisker: 2, q1: 2, median: 2, q3: 2, iqr: 0, outliers: [],
  }), /Médiane 2/)
  assert.match(render('scatter', [{ x: 0, y: 0 }]), /<title>0 · 0<\/title>/)
})

test('Les semaines ISO respectent le changement d’année et les périodes répétées', () => {
  const points = [{ x: '2025-S52', y: 1 }, { x: '202601', y: 2 }]
  const html = render('timeseries', points)
  assert.match(html, /<path/)
  assert.doesNotMatch(html, /uniformément/)
  assert.doesNotMatch(render('timeseries', [...points, points[1]]), /<path/)
})

test('Les dates proches d’Odissé occupent deux lignes sans déplacer les observations', () => {
  const html = render('timeseries', [
    { x: '2026-01-05', y: 2400 },
    { x: '2026-11-09', y: 640 },
    { x: '2026-11-16', y: 0 },
    { x: '2026-11-16', y: 150 },
  ])
  assert.match(html, /05\/01\/2026/)
  assert.match(html, /y="342"[^>]*><title>2026-11-09<\/title>09\/11\/2026/)
  assert.match(html, /y="322"[^>]*><title>2026-11-16<\/title>16\/11\/2026/)
  assert.match(html, /<title>2026-11-09 · 640<\/title>/)
  const xs = [...html.matchAll(/<circle cx="([^"]+)"/g)].map(m => Number(m[1]))
  assert.equal(xs.length, 4)
  assert.equal(xs[2], xs[3])
  assert.ok(Math.abs((xs[2] - xs[1]) / (xs[1] - xs[0]) - 7 / 308) < 1e-8)
})

test('Une série dense conserve tous les points et limite les graduations', () => {
  const data = Array.from({ length: 31 }, (_, i) => ({ x: '2026-01-' + String(i + 1).padStart(2, '0'), y: i }))
  const html = render('timeseries', data)
  assert.equal(html.match(/<circle /g).length, 31)
  assert.ok(html.match(/\/01\/2026/g).length < 31)
  assert.match(html, /31\/01\/2026/)
})

test('Les barres conservent les noms accentués', () => {
  assert.match(render('bar', [{ label: 'Île-de-France', count: 2, percentage: 100 }]), /Île-de-France/)
})

test('La carte trace les 13 régions métropolitaines et les cinq régions ultramarines', () => {
  const html = render('map', [{ regionCode: '01', value: 0 }, { regionCode: '99', value: 5 }])
  const codes = [...html.matchAll(/role="img" aria-label="(\d{2}) ·/g)].map(m => m[1])
  assert.deepEqual(codes.sort(), '01 02 03 04 06 11 24 27 28 32 44 52 53 75 76 84 93 94'.split(' '))
  assert.equal(html.match(/<path d="M/g).length, 18)
  assert.match(html, /01 · Guadeloupe · 0/)
  assert.match(html, /02 · Martinique · Sans données/)
  assert.match(html, /Valeur unique · 0/)
  assert.match(html, /99 = 5/)
  assert.match(html, /ODbL/)
})

test('La légende partage une échelle entre métropole et outre-mer, sans les codes inconnus', () => {
  const html = render('map', [{ regionCode: '01', value: -5 }, { regionCode: '84', value: 15 }, { regionCode: '99', value: 500 }])
  assert.match(html, /<span>-5<\/span><span>5<\/span><span>15<\/span>/)
  assert.match(html, /01 · Guadeloupe · -5/)
  assert.match(html, /84 · Auvergne-Rhône-Alpes · 15/)
  assert.match(render('map', [{ regionCode: '99', value: 1 }]), /Aucun code régional reconnu/)
})
