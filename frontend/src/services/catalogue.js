export function linkTo(path, values = {}) {
  const query = new URLSearchParams()
  for (const [name, value] of Object.entries(values)) {
    for (const item of Array.isArray(value) ? value : [value]) {
      if (item !== '' && item != null) query.append(name, item)
    }
  }
  const encoded = query.toString()
  return encoded ? `${path}?${encoded}` : path
}

export async function fetchCatalogue(path, signal) {
  let response
  try {
    response = await fetch(`/api${path}`, { signal })
  } catch (error) {
    if (signal.aborted) throw error
    throw new Error('Could not reach the catalogue. Check that the local servers are running.')
  }
  if (response.status === 404) throw new Error('This game could not be found.')
  if (response.status === 422) throw new Error('These filters are invalid. Reset the filters and try again.')
  if (!response.ok && path.startsWith('/igdb/')) {
    throw new Error('Live IGDB search is temporarily unavailable. Please try again.')
  }
  if (!response.ok) throw new Error('The catalogue is unavailable. Check that FastAPI and PostgreSQL are running.')
  return response.json()
}

const dateFormat = new Intl.DateTimeFormat('en-AU', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: 'UTC',
})

export function formatDate(value, fallback = 'Release date unknown') {
  return value ? dateFormat.format(new Date(`${value}T00:00:00Z`)) : fallback
}
