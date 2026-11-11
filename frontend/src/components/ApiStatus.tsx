/** Affiche le chargement ou l'erreur d'un appel à l'API. */
export function ApiStatus({ loading, error }: { loading: boolean; error: string | null }) {
  if (loading) return <p className="muted">Chargement…</p>
  if (error)
    return (
      <p className="api-error" role="alert">
        {error}
      </p>
    )
  return null
}

/** Bandeau qui rappelle que les données affichées sont fictives. */
export function DemoNotice() {
  return (
    <p className="demo-notice">
      Données de démonstration : elles seront remplacées par les vrais résultats.
    </p>
  )
}
