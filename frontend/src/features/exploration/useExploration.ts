import { useEffect, useState } from 'react'
import { api } from '../../api/client'
import type { ExplorationFilters } from '../../api/types'
import { describeError, type ApiState } from '../../hooks/useApi'
import { explorationRequest } from './filters'

/** Chaque application des filtres correspond à une nouvelle requête, même en cas de réessai. */
export function useExploration<T>(path: string, filters: ExplorationFilters, original?: ApiState<T>): ApiState<T> {
  const [result, setResult] = useState<{
    path: string
    filters: ExplorationFilters
    data: T | null
    error: string | null
  } | null>(null)
  const reuse = original !== undefined && !filters.length

  useEffect(() => {
    if (reuse) return
    const controller = new AbortController()
    const { signal } = controller
    api<T>(path, { ...explorationRequest(filters), signal })
      .then(data => {
        if (!signal.aborted) setResult({ path, filters, data, error: null })
      })
      .catch((error: unknown) => {
        if (!signal.aborted) setResult({ path, filters, data: null, error: describeError(error) })
      })
    return () => controller.abort()
  }, [path, filters, reuse])

  if (reuse) return original
  if (result?.path !== path || result.filters !== filters) return { data: null, error: null, loading: true }
  return { data: result.data, error: result.error, loading: false }
}
