import { useEffect, useState } from 'react'
import { fetchCatalogue } from '../services/catalogue.js'

export default function useCatalogue(path) {
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState(null)

  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    fetchCatalogue(path, controller.signal).then(
      (data) => setResult({ path, attempt, data }),
      (error) => {
        if (!controller.signal.aborted) {
          setResult({ path, attempt, error: error.message })
        }
      },
    )
    return () => controller.abort()
  }, [path, attempt])

  const current = result?.path === path && result.attempt === attempt ? result : {}
  return {
    ...current,
    loading: Boolean(path && !current.data && !current.error),
    retry: () => setAttempt((previous) => previous + 1),
  }
}
