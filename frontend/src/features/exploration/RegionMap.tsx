import { useState } from 'react'
import { extent, geoArea, geoConicConformal, geoMercator, geoPath, scaleLinear } from 'd3'
import type { FeatureCollection, MultiPolygon, Polygon } from 'geojson'
import type { ChartResult } from '../../api/types'
import contours from './regions-2026.geojson?raw'

type RegionData = Extract<ChartResult, { kind: 'map' }>['data']
type Boundaries = FeatureCollection<Polygon | MultiPolygon, { code: string; nom: string }>
const fmt = new Intl.NumberFormat('fr-FR', { maximumSignificantDigits: 6 }).format

// Contours administratifs de data.gouv.fr, généralisation 1 km, 4 mai 2026.
// Le fichier source reste intact. Seules les régions à deux chiffres sont tracées.
const source: Boundaries = JSON.parse(contours)
const regions = source.features.filter(f => /^\d{2}$/.test(f.properties.code))
for (const { geometry } of regions) {
  // D3 attend les anneaux extérieurs dans le sens horaire sur la sphère.
  const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates
  for (const polygon of polygons) {
    if (geoArea({ type: 'Polygon', coordinates: [polygon[0]] }) > 2 * Math.PI) {
      for (const ring of polygon) ring.reverse()
    }
  }
}

const mainland = regions.filter(f => !f.properties.code.startsWith('0'))
const projection = geoConicConformal().parallels([44, 49]).rotate([-3, 0]).center([0, 46.5])
  .fitExtent([[12, 12], [528, 492]], { type: 'FeatureCollection', features: mainland })

// Les tracés restent identiques quand la variable sélectionnée change.
const shapes = regions.map(feature => {
  const { code, nom } = feature.properties
  const inset = code.startsWith('0')
  const path = geoPath(inset ? geoMercator().fitExtent([[5, 5], [103, 75]], feature) : projection)
  const [x, y] = path.centroid(feature)
  return { code, name: nom, inset, outline: path(feature)!, x, y }
})
const codes = new Set(shapes.map(s => s.code))
const color = (amount: number) =>
  `color-mix(in srgb, var(--encre) ${amount}%, var(--accent-clair))`

export function RegionMap({ data }: { data: RegionData }) {
  const [active, setActive] = useState<string>()
  const values = new Map(data.map(d => [d.regionCode, d.value]))
  const mapped = data.filter(d => codes.has(d.regionCode))
  const unknown = data.filter(d => !codes.has(d.regionCode))
  const [low, high] = extent(mapped, d => d.value)
  const scale = scaleLinear().domain([low ?? 0, high ?? 0]).range([0, 100])
  const selected = shapes.find(s => s.code === active)
  const describe = (code: string) => {
    const value = values.get(code)
    return value === undefined ? 'Sans données' : fmt(value)
  }

  function draw(shape: typeof shapes[number]) {
    const { code, name, outline, x, y, inset } = shape
    const value = values.get(code)
    const amount = value === undefined ? undefined : scale(value)
    return (
      <g key={code}>
        <path d={outline} tabIndex={0} role="img" aria-label={`${code} · ${name} · ${describe(code)}`}
          fill={amount === undefined ? 'var(--bord)' : color(amount)}
          onPointerEnter={() => setActive(code)} onPointerLeave={() => setActive(undefined)}
          onFocus={() => setActive(code)} onBlur={() => setActive(undefined)}
          onClick={() => setActive(code)}
          onKeyDown={event => { if (event.key === 'Escape') setActive(undefined) }} />
        {!inset && <text x={x} y={y} textAnchor="middle" dy=".35em"
          fill={amount !== undefined && amount >= 52 ? 'var(--surface)' : 'var(--encre)'}>{code}</text>}
      </g>
    )
  }

  return (
    <div className="region-map">
      <div>
        <div className="map-main">
          <svg viewBox="0 0 540 504" aria-label="France métropolitaine et Corse">
            {shapes.filter(s => !s.inset).map(draw)}
          </svg>
          {selected && <div className="map-tip" role="tooltip" style={{
            top: selected.inset ? '94%' : Math.max(10, selected.y / 504 * 100 - 8) + '%',
            left: selected.inset ? '50%' : Math.max(26, Math.min(74, selected.x / 540 * 100)) + '%',
          }}>{selected.code} · {selected.name} · {describe(selected.code)}</div>}
        </div>
        <p className="muted">Outre-mer · Échelles distinctes</p>
        <div className="map-insets">
          {shapes.filter(s => s.inset).map(s => <div key={s.code}>
            <svg viewBox="0 0 108 80" aria-label={s.name}>{draw(s)}</svg>
            <small>{s.name}</small>
          </div>)}
        </div>
      </div>
      <aside className="map-key">
        <h3>Valeurs par région</h3>
        {low === undefined || high === undefined ? <p>Aucun code régional reconnu.</p> :
          low === high ? <p><i style={{ background: color(50) }} />Valeur unique · {fmt(low)}</p> :
          <>
            <div className="map-ramp" />
            <div className="map-ticks">
              {[0, 50, 100].map(t => <span key={t}>{fmt(scale.invert(t))}</span>)}
            </div>
          </>}
        <p><i />Sans données</p>
        <dl>
          {shapes.filter(s => values.has(s.code)).map(s =>
            <div key={s.code} className={s.code === active ? 'highlight' : ''}>
              <dt>{s.code} · {s.name}</dt><dd>{describe(s.code)}</dd>
            </div>)}
        </dl>
        {unknown.length > 0 && <p>Codes hors carte · {unknown.map(d => d.regionCode + ' = ' + fmt(d.value)).join(', ')}</p>}
        <small className="muted">Contours du 4 mai 2026 · <a href="https://www.data.gouv.fr/datasets/contours-administratifs">data.gouv.fr</a>
          {' · '}<a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL 1.0</a></small>
      </aside>
    </div>
  )
}
