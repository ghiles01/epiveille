import { useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import type {
  CategoricalStatistics,
  ColumnProfile,
  NumericStatistics,
  ProfileResult,
} from '../../api/types'
import { ApiStatus } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { useApi } from '../../hooks/useApi'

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
  const [params, setParams] = useSearchParams()
  const datasetId = params.get('datasetId') ?? ''
  const version = params.get('version') ?? '1'
  const selected = params.has('datasetId') || params.has('version')
  const valid = /^[1-9]\d*$/.test(datasetId) && Number.isSafeInteger(Number(datasetId))
    && /^[1-9]\d*$/.test(version) && Number(version) <= 2147483647

  return (
    <PagePlaceholder
      title="Exploration"
      description="Profil du jeu de données, statistiques, graphiques, corrélations et avertissements automatiques."
      lot="lot 1"
    >
      <form
        className="card profile-selection"
        key={params.toString()}
        onSubmit={(event) => {
          event.preventDefault()
          const form = new FormData(event.currentTarget)
          setParams({ datasetId: String(form.get('datasetId')).trim(), version: String(form.get('version')) })
        }}
      >
        <label className="field">
          Identifiant du jeu de données
          <input name="datasetId" inputMode="numeric" required defaultValue={datasetId} />
        </label>
        <label className="field">
          Version
          <input name="version" type="number" min="1" required defaultValue={version} />
        </label>
        <button type="submit">Afficher le profil</button>
        <Link to="/datasets">Importer un fichier</Link>
      </form>
      {!selected ? (
        <p className="muted">Importez un fichier puis cliquez sur « Explorer », ou saisissez son identifiant.</p>
      ) : valid ? (
        <ProfileView key={`${datasetId}-${version}`} datasetId={datasetId} version={version} />
      ) : (
        <p className="api-error" role="alert">Vérifiez l’identifiant et la version du jeu de données.</p>
      )}
    </PagePlaceholder>
  )
}

function ProfileView({ datasetId, version }: { datasetId: string; version: string }) {
  const { data, loading, error } = useApi<ProfileResult>(`/datasets/${datasetId}/profile?version=${version}`)
  const [view, setView] = useState<'profile' | 'statistics'>('profile')
  if (!data) return <ApiStatus loading={loading} error={error} />

  const { profile, warnings } = data
  return (
    <div className="profile-results">
      <h2>Jeu de données {datasetId} · Version {version}</h2>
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
      <div className="segmented" role="group" aria-label="Vue du jeu de données">
        <button aria-pressed={view === 'profile'} onClick={() => setView('profile')}>Profil</button>
        <button aria-pressed={view === 'statistics'} onClick={() => setView('statistics')}>Statistiques</button>
      </div>
      {view === 'profile' ? (
        <DataTable
          rows={profile.columns}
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
      ) : (
        <Statistics statistics={data.statistics} />
      )}
    </div>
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
