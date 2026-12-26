import { lazy, Suspense, useState } from 'react'
import { scaleLinear } from 'd3'
import type { ChartResult, ColumnProfile, ExplorationFilters, CorrelationMatrix, TargetCorrelations } from '../../api/types'
import { ApiStatus } from '../../components/ApiStatus'
import { useExploration } from './useExploration'
import { axes, chartPath, labels, numericNames, type Kind } from './chartOptions'
const Plot = lazy(async () => ({ default: (await import('./Plot')).Plot }))

interface Props {
  datasetId: number
  version: number
  columns: ColumnProfile[]
  filters: ExplorationFilters
  available: boolean
}

interface ViewProps {
  path: string
  filters: ExplorationFilters
}

function ColumnSelect({ label, names, value, onChange }: {
  label: string
  names: string[]
  value: string
  onChange: (value: string) => void
}) {
  return (
    <label className="field">{label}
      <select value={value} onChange={event => onChange(event.target.value)}>
        {names.map(name => <option key={name}>{name}</option>)}
      </select>
    </label>
  )
}

export function Charts({ datasetId, version, columns, filters, available }: Props) {
  const [kind, setKind] = useState<Kind>(numericNames(columns).length ? 'histogram' : 'bar')
  const [first, setFirst] = useState('')
  const [second, setSecond] = useState('')
  const { horizontal, vertical, x } = axes(columns, kind, first)
  if (!available) return null
  const y = vertical.includes(second) ? second : vertical[0]
  return (
    <section className="card visualization">
      <div className="form-grid">
        <label className="field">Graphique
          <select value={kind} onChange={event => {
            setKind(event.target.value as Kind)
            setFirst('')
            setSecond('')
          }}>
            {Object.entries(labels).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select>
        </label>
        {x && <ColumnSelect label={kind === 'map' ? 'Code région' : kind === 'timeseries' ? 'Date ou semaine' : 'Variable X'}
          names={horizontal} value={x} onChange={setFirst} />}
        {y && <ColumnSelect label="Valeur Y" names={vertical} value={y} onChange={setSecond} />}
      </div>
      {kind === 'map' && <p className="muted">Une seule valeur par région est nécessaire.</p>}
      {x ? <ChartView filters={filters} path={chartPath(datasetId, version, kind, x, y)} /> :
        <p className="muted">{kind === 'scatter' ? 'Choisissez un jeu avec deux colonnes numériques.' :
          'Ce graphique nécessite une colonne numérique et des axes compatibles.'}</p>}
    </section>
  )
}

function ChartView({ path, filters }: ViewProps) {
  const { data, loading, error } = useExploration<ChartResult>(path, filters)
  if (!data) return <ApiStatus loading={loading} error={error} />
  return <Suspense fallback={<p>Chargement du graphique…</p>}><Plot chart={data} /></Suspense>
}

const strength = scaleLinear().domain([0, 1]).range([0, 100]).clamp(true)
const format = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 3 })
const tone = (value: number) => value < 0 ? 'var(--erreur)' : 'var(--principal)'

export function Correlations({ datasetId, version, columns, filters, available }: Props) {
  const names = numericNames(columns)
  const [mode, setMode] = useState('pearson')
  const [target, setTarget] = useState(names[0])
  if (!available) return null
  const base = `/datasets/${datasetId}/correlations`
  if (names.length < 2) return <p className="muted">Deux colonnes numériques sont nécessaires.</p>
  return (
    <section className="card visualization">
      <div className="form-grid">
        <label className="field">Analyse
          <select value={mode} onChange={event => setMode(event.target.value)}>
            <option value="pearson">Matrice de Pearson</option>
            <option value="spearman">Matrice de Spearman</option>
            <option value="target">Pearson avec une cible</option>
          </select>
        </label>
        {mode === 'target' && <ColumnSelect label="Cible" names={names} value={target} onChange={setTarget} />}
      </div>
      {mode === 'target' && <p className="muted">De −1 à +1 · Rouge pour les relations négatives, bleu pour les positives.</p>}
      {mode === 'target'
        ? <TargetView filters={filters} path={`${base}/target?${new URLSearchParams({ version: String(version), target })}`} />
        : <MatrixView filters={filters} path={`${base}?version=${version}&method=${mode}`} />}
    </section>
  )
}

function MatrixView({ path, filters }: ViewProps) {
  const { data, loading, error } = useExploration<CorrelationMatrix>(path, filters)
  if (!data) return <ApiStatus loading={loading} error={error} />
  return <Heatmap data={data} />
}

export function Heatmap({ data }: { data: CorrelationMatrix }) {
  return (
    <>
      <div className="correlation-key">
        <div className="correlation-scale">
          <div className="correlation-ramp" />
          <div className="correlation-ticks">
            <span>−1</span><span>−0,5</span><span>0</span><span>+0,5</span><span>+1</span>
          </div>
        </div>
        <span><b className="undefined-correlation">—</b> Corrélation indéfinie</span>
      </div>
      <div className="table-wrap">
      <table className="heatmap">
        <caption>Corrélations de {data.method === 'pearson' ? 'Pearson' : 'Spearman'} · n indique le nombre de paires disponibles.</caption>
        <thead><tr><th scope="col">Variable</th>
          {data.columns.map(name => <th scope="col" key={name}>{name}</th>)}
        </tr></thead>
        <tbody>
          {data.matrix.map((row, i) => <tr key={data.columns[i]}>
            <th scope="row">{data.columns[i]}</th>
            {row.map((v, j) => <td key={data.columns[j]}
              className={v === null ? 'undefined-correlation' : undefined}
              style={v === null ? undefined : {
                background: `color-mix(in srgb, var(${v < 0 ? '--negative' : '--positive'}) ${strength(Math.abs(v))}%, var(--surface))`,
                // Seuils de contraste propres aux deux dégradés sRGB de la légende.
                color: v <= -0.725 || v >= 0.752 ? 'var(--surface)' : 'var(--matrix-ink)',
            }}>
              <strong>{v === null ? '—' : format.format(v)}</strong>
              <small>n = {data.counts[i][j]}</small>
            </td>)}
          </tr>)}
        </tbody>
      </table>
      </div>
    </>
  )
}

function TargetView({ path, filters }: ViewProps) {
  const { data, loading, error } = useExploration<TargetCorrelations>(path, filters)
  if (!data) return <ApiStatus loading={loading} error={error} />
  const entries = Object.entries(data.correlations).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
  if (!entries.length) return <p>Aucune corrélation définie avec cette cible.</p>
  const position = scaleLinear().domain([-1, 1]).range([0, 100])
  return (
    <>
      <p>Corrélations définies avec <strong>{data.target}</strong>, par intensité décroissante.</p>
      {entries.map(([name, value]) => <div className="measure-row" key={name}>
        <span>{name}</span>
        <div className="measure-track centered" aria-hidden="true">
          <div style={{ marginLeft: Math.min(50, position(value)) + '%',
            width: Math.abs(position(value) - 50) + '%', background: tone(value) }} />
        </div>
        <strong>{format.format(value)}</strong>
      </div>)}
    </>
  )
}
