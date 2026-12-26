import { Fragment, type ReactNode } from 'react'
import { Link, useSearchParams } from 'react-router'

interface DatasetSelectionProps {
  action: string
  children: (selection: { datasetId: number; version: number }) => ReactNode
  empty?: ReactNode
}

/** L'adresse désigne la version active. Changer de version réinitialise son espace de travail. */
export function DatasetSelection({ action, children, empty }: DatasetSelectionProps) {
  const [params, setParams] = useSearchParams()
  const datasetId = params.get('datasetId') ?? ''
  const version = params.get('version') ?? '1'
  const selected = params.has('datasetId') || params.has('version')
  const valid = /^[1-9]\d*$/.test(datasetId) && Number.isSafeInteger(Number(datasetId))
    && /^[1-9]\d*$/.test(version) && Number(version) <= 2147483647

  return (
    <>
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
          <input name="version" type="number" min="1" max="2147483647" required defaultValue={version} />
        </label>
        <button type="submit">{action}</button>
        <Link to="/datasets">Importer un fichier</Link>
      </form>
      {!selected ? (
        empty ?? <p className="muted">Importez un fichier puis cliquez sur « Explorer », ou saisissez son identifiant.</p>
      ) : valid ? (
        <Fragment key={`${datasetId}-${version}`}>
          {children({ datasetId: Number(datasetId), version: Number(version) })}
        </Fragment>
      ) : (
        <p className="api-error" role="alert">Vérifiez l’identifiant et la version du jeu de données.</p>
      )}
    </>
  )
}
