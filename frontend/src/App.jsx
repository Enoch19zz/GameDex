import { useEffect, useState } from 'react'

const messages = {
  checking: 'Checking the backend connection…',
  connected: 'Backend connected',
  unavailable: 'Backend unavailable. Check that the FastAPI server is running.',
}

export default function App() {
  const [status, setStatus] = useState('checking')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function checkBackend() {
      try {
        const response = await fetch('/api/health', { signal: controller.signal })
        if (!response.ok) {
          setStatus('unavailable')
          return
        }

        const data = await response.json()
        setStatus(data.status === 'ok' ? 'connected' : 'unavailable')
      } catch {
        if (!controller.signal.aborted) {
          setStatus('unavailable')
        }
      }
    }

    checkBackend()
    return () => controller.abort()
  }, [attempt])

  function retry() {
    setStatus('checking')
    setAttempt((previous) => previous + 1)
  }

  return (
    <main className="grid min-h-screen place-items-center bg-slate-950 px-5 py-12 text-slate-100">
      <div className="w-full max-w-lg rounded-2xl border border-slate-700 bg-slate-900 p-6 sm:p-10">
        <h1 className="text-4xl font-bold tracking-tight">GameAtlas</h1>
        <p className="mt-6 text-slate-200" role="status">{messages[status]}</p>
        {status === 'unavailable' && (
          <button
            className="mt-4 rounded-lg bg-sky-300 px-4 py-2 font-semibold text-slate-950 hover:bg-sky-200 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-sky-300"
            onClick={retry}
            type="button"
          >
            Retry
          </button>
        )}
      </div>
    </main>
  )
}
