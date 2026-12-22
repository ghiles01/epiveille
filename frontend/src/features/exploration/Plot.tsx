import { extent, line, max, scaleLinear, utcParse } from 'd3'
import type { ChartResult } from '../../api/types'
import { labels } from './chartOptions'
import { RegionMap } from './RegionMap'

const fmt = new Intl.NumberFormat('fr-FR', { maximumSignificantDigits: 6 }).format
const left = 95
const right = 755
const bottom = 300

function axis(values: number[], start: number, end: number) {
  const [lo, hi] = extent(values) as [number, number]
  const pad = lo === hi ? Math.abs(lo) * 0.05 || 1 : 0
  return scaleLinear().domain([lo - pad, hi + pad]).range([start, end]).nice(6)
}

type Scale = ReturnType<typeof axis>

/** Place les dates sur deux lignes en réservant d'abord la dernière période. */
function TimeLabels({ x, labels, baseline }: { x: Scale; labels: Map<number, string>; baseline: number }) {
  const nextEdge = [Infinity, Infinity]
  const ticks = []
  for (const [position, raw] of Array.from(labels).reverse()) {
    const date = raw.replace(/^(\d{4})-(\d{2})-(\d{2})$/, '$3/$2/$1')
    const label = date.length > 13 ? date.slice(0, 12) + '…' : date
    const center = x(position)
    const halfWidth = label.length * 5 + 6
    const row = nextEdge.findIndex(edge => center + halfWidth <= edge)
    if (row === -1) continue
    nextEdge[row] = center - halfWidth
    ticks.push(
      <g key={position}>
        <line x1={center} x2={center} y1={baseline} y2={baseline + 6} />
        <text x={center} y={baseline + 22 + row * 20} textAnchor="middle">
          <title>{raw}</title>{label}
        </text>
      </g>,
    )
  }
  return <g>{ticks.reverse()}</g>
}

function Axes({ x, y, labels, baseline = bottom, counts = false }: {
  x: Scale
  y?: Scale
  labels?: Map<number, string>
  baseline?: number
  counts?: boolean
}) {
  const ticks = x.ticks(6)
  const stride = Math.ceil(ticks.length / 5)
  return (
    <g className="plot-axis">
      {y?.ticks(6).filter(t => !counts || Number.isInteger(t)).map(t =>
        <g key={t} transform={`translate(0,${y(t)})`}>
          <line x1={left} x2={right} />
          <text x={left - 10} textAnchor="end" dy="0.35em">{fmt(t)}</text>
        </g>)}
      <line x1={left} x2={right} y1={baseline} y2={baseline} />
      {labels ? <TimeLabels x={x} labels={labels} baseline={baseline} /> :
        ticks.map((t, i) => i % stride === 0 &&
          <text key={t} x={x(t)} y={baseline + 24} textAnchor="middle">{fmt(t)}</text>)}
    </g>
  )
}

export function Plot({ chart }: { chart: ChartResult }) {
  if (Array.isArray(chart.data) && !chart.data.length) return <p>Aucune observation disponible.</p>
  return (
    <figure>
      <figcaption>{labels[chart.kind]} · {chart.y ? `${chart.y} selon ${chart.x}` : chart.x}</figcaption>
      {chart.kind === 'bar' ? <Bars data={chart.data} /> :
        chart.kind === 'map' ? <RegionMap data={chart.data} /> :
        chart.kind === 'boxplot' ? <Box data={chart.data} /> :
        chart.kind === 'histogram' ? <Histogram data={chart.data} /> : <Points chart={chart} />}
    </figure>
  )
}

type Data<K extends ChartResult['kind']> = Extract<ChartResult, { kind: K }>['data']

function Histogram({ data }: { data: Data<'histogram'> }) {
  const x = axis([data[0].lower, data[data.length - 1].upper], left, right)
  const y = axis([0, max(data, d => d.count)!], bottom, 25)
  return (
    <>
      <p className="muted">Effectif par intervalle</p>
      <svg viewBox="0 0 820 340" role="img" aria-label="Histogramme des effectifs">
        <Axes x={x} y={y} counts />
        {data.map((d, i) => <g key={i}>
          <rect x={x(d.lower)} y={y(d.count)} width={Math.max(0.5, x(d.upper) - x(d.lower) - 1)}
            height={bottom - y(d.count)}>
            <title>{`${fmt(d.lower)} à ${fmt(d.upper)} · ${d.count} observation${d.count === 1 ? '' : 's'}`}</title>
          </rect>
          {data.length <= 20 && <text x={x((d.lower + d.upper) / 2)} y={y(d.count) - 7}
            textAnchor="middle" fill="var(--encre)">{d.count}</text>}
        </g>)}
      </svg>
    </>
  )
}

function Box({ data: d }: { data: Data<'boxplot'> }) {
  const x = axis([d.lowerWhisker, d.upperWhisker, ...d.outliers], left, right)
  return (
    <>
      <svg viewBox="0 0 820 175" role="img" aria-label="Quartiles, moustaches et valeurs atypiques">
        <Axes x={x} baseline={130} />
        <g stroke="var(--principal)" strokeWidth="2">
          <line x1={x(d.lowerWhisker)} x2={x(d.upperWhisker)} y1="70" y2="70" />
          {[d.lowerWhisker, d.upperWhisker].map((v, i) =>
            <line key={i} x1={x(v)} x2={x(v)} y1="50" y2="90" />)}
          <rect x={x(d.q1)} width={x(d.q3) - x(d.q1)} y="35" height="70" fill="var(--principal-clair)" />
          <line x1={x(d.median)} x2={x(d.median)} y1="35" y2="105" strokeWidth="4" />
        </g>
        {d.outliers.map((v, i) => <circle key={i} cx={x(v)} cy="70" r="5" fill="var(--erreur)">
          <title>{fmt(v)}</title></circle>)}
      </svg>
      <p>Q1 {fmt(d.q1)} · Médiane {fmt(d.median)} · Q3 {fmt(d.q3)} · Écart interquartile {fmt(d.iqr)}</p>
      <p className="muted">Moustaches de {fmt(d.lowerWhisker)} à {fmt(d.upperWhisker)} · Valeurs atypiques en rouge ({d.outliers.length})</p>
    </>
  )
}

const parseWeek = utcParse('%G-S%V-%u')

function timestamp(value: string) {
  const week = value.trim().replace(/^(\d{4})(\d{2})(?:\.0+)?$/, '$1-S$2')
  if (/^\d{4}-S\d{2}$/.test(week)) return parseWeek(week + '-1')?.getTime()
  if (/^\d{4}-\d{2}-\d{2}/.test(week)) return Date.parse(week)
}

function Points({ chart }: { chart: Extract<ChartResult, { kind: 'scatter' | 'timeseries' }> }) {
  const time = chart.kind === 'timeseries'
  const dates = time ? chart.data.map(p => timestamp(p.x)) : []
  const ordinal = dates.some(v => !Number.isFinite(v))
  const positions = new Map<string, number>()
  const ticks = new Map<number, string>()
  const points = chart.data.map((p, i) => {
    if (typeof p.x === 'number') return { ...p, position: p.x }
    if (!positions.has(p.x)) positions.set(p.x, positions.size)
    const position = ordinal ? positions.get(p.x)! : dates[i]!
    ticks.set(position, p.x)
    return { ...p, position }
  })
  const x = axis(points.map(p => p.position), left, right)
  const y = axis(points.map(p => p.y), bottom, 22)
  const repeated = time && ticks.size < points.length
  const path = line<typeof points[number]>().x(p => x(p.position)).y(p => y(p.y))
  return (
    <>
      <p className="muted">{points.length} observations · X = {chart.x} · Y = {chart.y}</p>
      {repeated && <p>Plusieurs valeurs partagent une même période. Les points restent séparés.</p>}
      {ordinal && <p>Périodes espacées uniformément dans l’ordre fourni par le serveur.</p>}
      <svg viewBox={time ? '0 0 820 360' : '0 0 820 340'} role="img" aria-label={labels[chart.kind]}>
        <Axes x={x} y={y} labels={time ? ticks : undefined} />
        {time && !repeated && <path d={path(points) ?? undefined} stroke="var(--principal)" strokeWidth="2" fill="none" />}
        {points.map((p, i) => <circle key={i} cx={x(p.position)} cy={y(p.y)} r={points.length > 500 ? 3 : 5} opacity=".78">
          <title>{`${typeof p.x === 'number' ? fmt(p.x) : p.x} · ${fmt(p.y)}`}</title>
        </circle>)}
      </svg>
    </>
  )
}

function Bars({ data }: { data: Data<'bar'> }) {
  const width = scaleLinear().domain([0, max(data, d => d.count)!]).range([0, 100])
  return (
    <div className="bar-list">
      {data.map((d, i) => <div key={i} className="measure-row">
        <span>{d.label}</span>
        <div className="measure-track" aria-hidden="true"><div style={{ width: width(d.count) + '%' }} /></div>
        <strong>{d.count} · {fmt(d.percentage)} %</strong>
      </div>)}
    </div>
  )
}
