import { useEffect, useState } from 'react'
import { ApiError, api } from '../api/client'

export interface ApiState<T> {
  data: T | null
  error: string | null
  loading: boolean
}

interface Loaded<T> {
  path: string
  data: T | null
  error: string | null
}

/**
 * Charge une route GET du backend. Exemple : const { data } = useApi<Alert[]>('/alerts')
 *
 * Quand path change, data repasse à null le temps du nouveau chargement : on n'affiche
 * jamais les données d'une ancienne adresse avec la nouvelle.
 */
export function useApi<T>(path: string): ApiState<T> {
  const [loaded, setLoaded] = useState<Loaded<T> | null>(null)

  useEffect(() => {
    let cancelled = false
    api<T>(path)
      .then((data) => {
        if (!cancelled) setLoaded({ path, data, error: null })
      })
      .catch((error: unknown) => {
        if (!cancelled) setLoaded({ path, data: null, error: describeError(error) })
      })
    return () => {
      cancelled = true
    }
  }, [path])

  if (loaded === null || loaded.path !== path) {
    return { data: null, error: null, loading: true }
  }
  return { data: loaded.data, error: loaded.error, loading: false }
}

/** Message lisible pour une erreur d'appel à l'API. */
export function describeError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 403) return 'Vous n’avez pas les droits pour voir ces données.'
    return error.message
  }
  return 'Le serveur ne répond pas.'
}
