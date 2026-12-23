import { useState } from 'react'
import { Link } from 'react-router'
import type {
  CategoricalStatistics,
  ColumnProfile,
  ExplorationFilters,
  NumericStatistics,
  ProfileResult,
} from '../../api/types'
import { ApiStatus } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { DatasetSelection } from '../../components/forms/DatasetSelection'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { useApi } from '../../hooks/useApi'
import { FilterPanel } from './FilterPanel'
import { useExploration } from './useExploration'
import { Charts, Correlations } from './Visualizations'

const typeLabels: Record<ColumnProfile['type'], string> = {
  number: 'Numérique',
  category: 'Catégorie',
  boolean: 'Booléen',
  date: 'Date',
  text: 'Texte',
}

const numbers = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 3 })

function format(value: number | null) {
  return value === null ? '—' : numbers.format(value)
}

export function ExplorationPage() {
  return (
    <PagePlaceholder
      title="Exploration"
      description="Profil du jeu de données, statistiques, graphiques, corrélations et avertissements automatiques."
      lot="lot 1"
    >
      <DatasetSelection action="Afficher le profil">
        {(selection) => <ProfileView {...selection} />}
      </DatasetSelection>
    </PagePlaceholder>
  )
}

function ProfileView({ datasetId, version }: { datasetId: number; version: number }) {
  const path = `/datasets/${datasetId}/profile?version=${version}`
  const original = useApi<ProfileResult>(path)
  const [filters, setFilters] = useState<ExplorationFilters>([])
  const { data, loading, error } = useExploration(path, filters, original)
  const [view, setView] = useState<'profile' | 'statistics' | 'charts' | 'correlations'>('profile')
  if (!original.data) return <ApiStatus loading={original.loading} error={original.error} />

  const available = !!data?.profile.rowCount
  const visualization = { datasetId, version, columns: original.data.profile.columns, filters, available }
  return (
    <div className="profile-results">
      <div className="workshop-heading">
        <h2>Jeu de données {datasetId} · Version {version}</h2>
        <Link className="button" to={`/preprocessing?datasetId=${datasetId}&version=${version}`}>
          Prétraiter ce jeu
        </Link>
      </div>
      <FilterPanel original={original.data} applied={filters} onApply={setFilters} />
      <ApiStatus loading={loading} error={error} />
      {data && filters.length > 0 && (
        <p role="status">{available
          ? `Lignes sélectionnées · ${format(data.profile.rowCount)} sur ${format(original.data.profile.rowCount)}`
          : 'Aucune donnée ne correspond aux filtres sélectionnés.'}</p>
      )}
      {data && <Summary data={data} />}
      <div className="segmented" role="group" aria-label="Vue du jeu de données">
        <button aria-pressed={view === 'profile'} onClick={() => setView('profile')}>Profil</button>
        <button aria-pressed={view === 'statistics'} onClick={() => setView('statistics')}>Statistiques</button>
        <button aria-pressed={view === 'charts'} onClick={() => setView('charts')}>Graphiques</button>
        <button aria-pressed={view === 'correlations'} onClick={() => setView('correlations')}>Corrélations</button>
      </div>
      {view === 'profile' && data && available && (
        <DataTable
          rows={data.profile.columns}
          rowKey={(column) => column.name}
          columns={[
            { header: 'Colonne', render: (c) => <strong>{c.name}</strong> },
            { header: 'Type', render: (c) => <span className="badge">{typeLabels[c.type]}</span> },
            { header: 'Manquantes', render: (c) => format(c.missingCount) },
            { header: '% manquant', render: (c) => `${format(c.missingPercentage)} %` },
            { header: 'Valeurs distinctes', render: (c) => format(c.uniqueCount) },
            { header: 'Valeurs répétées', render: (c) => format(c.duplicateCount) },
          ]}
        />
      )}
      {view === 'statistics' && data && available && <Statistics statistics={data.statistics} />}
      {view === 'charts' && <Charts {...visualization} />}
      {view === 'correlations' && <Correlations {...visualization} />}
    </div>
  )
}

function Summary({ data: { profile, warnings } }: { data: ProfileResult }) {
  return (
    <>
      <div className="metrics">
        <div className="metric">
          <span className="metric-label">Lignes</span>
          <span className="metric-value">{format(profile.rowCount)}</span>
        </div>
        <div className="metric">
          <span className="metric-label">Colonnes</span>
          <span className="metric-value">{format(profile.columnCount)}</span>
        </div>
        <div className="metric">
          <span className="metric-label">Valeurs manquantes</span>
          <span className="metric-value">{format(profile.missingCount)}</span>
          <span className="metric-help">{format(profile.missingPercentage)} % des cellules</span>
        </div>
        <div className="metric">
          <span className="metric-label">Lignes dupliquées</span>
          <span className="metric-value">{format(profile.duplicateRows)}</span>
        </div>
      </div>
      {warnings.length > 0 && (
        <aside className="profile-warnings">
          <strong>Avertissements sur les données</strong>
          <ul>
            {warnings.map((warning) => (
              <li key={`${warning.type}-${warning.column}`}>
                <strong>{warning.column}</strong> — {warning.message}
              </li>
            ))}
          </ul>
        </aside>
      )}
    </>
  )
}

function Statistics({ statistics }: { statistics: ProfileResult['statistics'] }) {
  const numeric: (NumericStatistics & { name: string })[] = []
  const categories: (CategoricalStatistics & { name: string })[] = []
  for (const [name, stats] of Object.entries(statistics)) {
    if (stats.type === 'number') numeric.push({ ...stats, name })
    else categories.push({ ...stats, name })
  }

  if (!numeric.length && !categories.length) {
    return <p className="muted">Aucune statistique numérique ou catégorielle disponible.</p>
  }
  return (
    <>
      {numeric.length > 0 && (
        <section>
          <h2>Variables numériques</h2>
          <p className="muted">Les valeurs manquantes sont exclues. Un tiret indique une mesure indéfinie.</p>
          <DataTable
            rows={numeric}
            rowKey={(row) => row.name}
            columns={[
              { header: 'Colonne', render: (r) => <strong>{r.name}</strong> },
              { header: 'Effectif', render: (r) => format(r.count) },
              { header: 'Moyenne', render: (r) => format(r.mean) },
              { header: 'Écart-type', render: (r) => format(r.std) },
              { header: 'Min', render: (r) => format(r.min) },
              { header: 'Q1', render: (r) => format(r.q1) },
              { header: 'Médiane', render: (r) => format(r.median) },
              { header: 'Q3', render: (r) => format(r.q3) },
              { header: 'Max', render: (r) => format(r.max) },
            ]}
          />
        </section>
      )}
      {categories.length > 0 && <h2>Variables catégorielles et booléennes</h2>}
      {categories.map((column) => (
        <details className="card profile-frequencies" key={column.name}>
          <summary>
            <strong>{column.name}</strong> · {format(column.count)} valeurs renseignées
          </summary>
          <p>Valeurs les plus fréquentes : {column.mode.join(', ')}</p>
          <DataTable
            rows={column.frequencies}
            rowKey={(row) => row.value}
            columns={[
              { header: 'Valeur', render: (r) => r.value },
              { header: 'Effectif', render: (r) => format(r.count) },
              { header: 'Fréquence', render: (r) => `${format(r.percentage)} %` },
            ]}
          />
        </details>
      ))}
    </>
  )
}
