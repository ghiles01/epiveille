import { useState } from 'react'
import { Link } from 'react-router'
import { api } from '../../api/client'
import type { DatasetSummary } from '../../api/types'
import { ApiStatus, DemoNotice } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { describeError, useApi } from '../../hooks/useApi'

export function DatasetsPage() {
  const { data, error, loading } = useApi<DatasetSummary[]>('/datasets')
  const [file, setFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [uploaded, setUploaded] = useState<DatasetSummary | null>(null)
  const [uploadError, setUploadError] = useState<string | null>(null)

  async function handleUpload(form: HTMLFormElement) {
    if (!file || uploading) return

    const body = new FormData()
    body.append('file', file)
    setUploading(true)
    setUploadError(null)
    try {
      const result = await api<DatasetSummary>('/datasets', { method: 'POST', body })
      setUploaded(result)
      form.reset()
      setFile(null)
    } catch (e) {
      setUploadError(describeError(e))
    } finally {
      setUploading(false)
    }
  }

  return (
    <PagePlaceholder
      title="Jeux de données"
      description="Le catalogue : données collectées chaque semaine et fichiers importés, avec leurs versions."
      lot="lot 1"
      endpoints={['GET /api/datasets', 'GET /api/datasets/{id}']}
      files={[
        'backend/src/main/java/fr/epiveille/dataset/DatasetController.java',
        'ml-service/src/epiveille_ml/data/',
      ]}
    >
      <h2 id="upload-title">Importer un jeu de données</h2>
      <form
        className="card"
        aria-labelledby="upload-title"
        onSubmit={(event) => {
          event.preventDefault()
          void handleUpload(event.currentTarget)
        }}
      >
        <div className="dataset-upload">
          <label className="dataset-picker">
            <input
              type="file"
              name="file"
              accept=".csv,.xlsx"
              aria-describedby="upload-formats"
              required
              disabled={uploading}
              onChange={(event) => {
                setFile(event.currentTarget.files?.[0] ?? null)
                setUploaded(null)
                setUploadError(null)
              }}
            />
            {file ? 'Changer de fichier' : 'Choisir un fichier'}
          </label>
          <span className="dataset-filename">
            {file?.name ?? 'Aucun fichier sélectionné'}
          </span>
          <button type="submit" disabled={!file || uploading}>
            {uploading ? 'Import en cours…' : 'Importer'}
          </button>
        </div>
        <small className="muted" id="upload-formats">Formats acceptés : CSV et Excel (.xlsx)</small>
        <div role="status">
          {uploaded && (
            <div className="dataset-success badge-ok">
              <strong>{uploaded.name} importé avec succès</strong>
              <span>Version {uploaded.latestVersion} · Identifiant <code>{uploaded.id}</code></span>
              <Link
                className="button"
                to={`/exploration?datasetId=${uploaded.id}&version=${uploaded.latestVersion}`}
              >
                Explorer
              </Link>
              <Link to={`/preprocessing?datasetId=${uploaded.id}&version=${uploaded.latestVersion}`}>
                Prétraiter
              </Link>
            </div>
          )}
        </div>
        {uploadError && (
          <p className="api-error" role="alert">
            {uploadError}
          </p>
        )}
      </form>

      <h2>Catalogue de démonstration</h2>
      <ApiStatus loading={loading} error={error} />
      {data && (
        <>
          <DemoNotice />
          <DataTable
            rows={data}
            rowKey={(d) => d.id}
            columns={[
              { header: 'Nom', render: (d) => d.name },
              { header: 'Origine', render: (d) => (d.origin === 'COLLECTED' ? 'Collecte' : 'Import') },
              { header: 'Version', render: (d) => `v${d.latestVersion}` },
              { header: 'Description', render: (d) => d.description },
            ]}
          />
        </>
      )}
    </PagePlaceholder>
  )
}
