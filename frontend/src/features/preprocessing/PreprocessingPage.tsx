import { Link } from 'react-router'
import type { Algorithm, ProfileResult } from '../../api/types'
import { ApiStatus } from '../../components/ApiStatus'
import { DatasetSelection } from '../../components/forms/DatasetSelection'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { AlgorithmsTable } from '../../components/AlgorithmsTable'
import { useApi } from '../../hooks/useApi'
import { RecipeEditor } from './RecipeEditor'

export function PreprocessingPage() {
  return (
    <PagePlaceholder
      title="Prétraitement"
      description="Construire une recette : une suite d’étapes appliquées aux données, avec un aperçu avant et après."
      lot="lot 2"
    >
      <DatasetSelection
        action="Charger le jeu"
        empty={
          <>
            <p className="muted">Saisissez un identifiant ou cliquez sur « Prétraiter » après un import.</p>
            <h2>Méthodes de prétraitement</h2>
            <AlgorithmsTable family="preprocessing" />
          </>
        }
      >
        {(selection) => <Workshop {...selection} />}
      </DatasetSelection>
    </PagePlaceholder>
  )
}

function Workshop({ datasetId, version }: { datasetId: number; version: number }) {
  const methods = useApi<Algorithm[]>('/preprocessing/steps')
  const source = useApi<ProfileResult>(`/datasets/${datasetId}/profile?version=${version}`)
  const error = source.error ?? methods.error
  if (!methods.data || !source.data) {
    return <ApiStatus loading={!error && (source.loading || methods.loading)} error={error} />
  }
  const { profile } = source.data
  const available = methods.data.filter((method) => method.implemented)
  return (
    <>
      <div className="workshop-heading">
        <h2>Recette de prétraitement</h2>
        <Link to={`/exploration?datasetId=${datasetId}&version=${version}`}>Consulter le profil</Link>
      </div>
      <p className="muted">
        Jeu {datasetId} · Version {version} · {profile.rowCount} lignes · {profile.columnCount} colonnes
      </p>
      {available.length ? (
        <RecipeEditor
          datasetId={datasetId}
          version={version}
          methods={available}
          columns={profile.columns.map((column) => column.name)}
        />
      ) : <p>Aucune méthode disponible.</p>}
    </>
  )
}
