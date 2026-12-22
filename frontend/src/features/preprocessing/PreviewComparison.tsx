import { useState } from 'react'
import type { PreviewResult, PreviewTable } from '../../api/types'
import { DataTable } from '../../components/DataTable'

const numbers = new Intl.NumberFormat('fr-FR', { maximumSignificantDigits: 7 })

function cell(value: PreviewTable['rows'][number][number]) {
  if (value === null) return <span className="badge badge-todo">Manquant</span>
  if (typeof value === 'boolean') return value ? 'Vrai' : 'Faux'
  if (typeof value === 'number') return <span title={String(value)}>{numbers.format(value)}</span>
  return value
}

export function PreviewComparison({ result }: { result: PreviewResult }) {
  const [side, setSide] = useState<'before' | 'after'>('after')
  const table = result[side]
  const measures = [
    { key: 'rowCount', label: 'Lignes' },
    { key: 'columnCount', label: 'Colonnes' },
    { key: 'missingCount', label: 'Valeurs manquantes' },
  ] as const

  return (
    <section className="recipe-preview">
      <h2>Résultat de la simulation</h2>
      <div className="metrics">
        {measures.map(({ key, label }) => (
          <div className="metric" key={key}>
            <span className="metric-label">{label}</span>
            <span className="metric-value">
              <span className="muted">{result.before[key].toLocaleString('fr-FR')}</span>
              {' → '}{result.after[key].toLocaleString('fr-FR')}
            </span>
            <span className="metric-help">Avant → Après</span>
          </div>
        ))}
      </div>
      <div className="workshop-heading">
        <div className="segmented" role="group" aria-label="Tableau à afficher">
          <button type="button" aria-pressed={side === 'before'} onClick={() => setSide('before')}>Avant</button>
          <button type="button" aria-pressed={side === 'after'} onClick={() => setSide('after')}>Après</button>
        </div>
        <span className="muted">Lignes affichées · {table.rows.length} sur {table.rowCount.toLocaleString('fr-FR')}</span>
      </div>
      <DataTable<{ index: number; values: PreviewTable['rows'][number] }>
        key={side}
        rows={table.rows.map((values, index) => ({ index, values }))}
        rowKey={(row) => row.index}
        columns={table.columns.map((name, index) => ({
          header: name,
          render: (row) => cell(row.values[index]),
        }))}
      />
    </section>
  )
}
