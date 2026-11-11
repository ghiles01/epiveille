import { useEffect, useState } from 'react'
import { ApiError, api } from '../api/client'

export interface ApiState<T> {
  data: T | null
  error: string | null
  loading: boolean
}

/** Charge une route GET du backend. Exemple : const { data } = useApi<Alert[]>('/alerts') */
export function useApi<T>(path: string): ApiState<T> {
  const [state, setState] = useState<ApiState<T>>({ data: null, error: null, loading: true })

  useEffect(() => {
    let cancelled = false
    api<T>(path)
      .then((data) => {
        if (!cancelled) setState({ data, error: null, loading: false })
      })
      .catch((error: unknown) => {
        if (!cancelled) setState({ data: null, error: describeError(error), loading: false })
      })
    return () => {
      cancelled = true
    }
  }, [path])

  return state
}

function describeError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 403) return 'Vous n’avez pas les droits pour voir ces données.'
    return error.message
  }
  return 'Le serveur ne répond pas.'
}
