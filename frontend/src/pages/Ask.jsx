import { useState } from 'react'
import { Cover } from '../components/CatalogueUI.jsx'

const example = 'I liked Pokémon Scarlet. Find a turn-based RPG on Switch with an English interface.'

export default function Ask() {
  const [question, setQuestion] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function search(event) {
    event.preventDefault()
    if (loading || question.trim().length < 3) return
    setError('')
    setResult(null)
    setLoading(true)
    try {
      const response = await fetch('/api/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: question.trim() }),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Search failed. Try again.')
      setResult(data)
    } catch (error) {
      setError(error.message)
    } finally {
      setLoading(false)
    }
  }

  const criteria = result?.criteria
  const filters = criteria ? [
    criteria.game_title && `Title · ${criteria.game_title}`,
    criteria.similar_to && `Game or series · ${criteria.similar_to}`,
    criteria.platform && (criteria.platform_exclusive ? `${criteria.platform} only` : criteria.platform),
    ...criteria.genres,
    criteria.language && (criteria.language_type === 'any' ? criteria.language : `${criteria.language} ${criteria.language_type}`),
  ].filter(Boolean) : []

  return (
    <div className="inner-page">
      <div className="page-heading">
        <h1>Ask GameAtlas</h1>
        <p>Describe a game you’d like to play. GameAtlas checks the matches against IGDB.</p>
      </div>
      <form className="ask-form" onSubmit={search}>
        <label className="field">
          What would you like to play?
          <textarea value={question} onChange={(event) => setQuestion(event.target.value)}
            placeholder={example} minLength={3} maxLength={500} rows={3} required />
        </label>
        <div className="ask-actions">
          <button className="button button-primary" disabled={loading} type="submit">Find games</button>
          <button className="clear-link" type="button" onClick={() => setQuestion(example)}>Use example</button>
        </div>
      </form>
      {loading && <p className="status-box" role="status">Checking the catalogue…</p>}
      {error && <p className="status-box status-error" role="alert">{error}</p>}
      {result && (
        <section aria-label="Recommendations">
          {filters.length > 0 && <p className="ask-criteria">Interpreted request · {filters.join(' · ')}</p>}
          {criteria.unsupported.length > 0 && (
            <p className="ask-criteria">Filters Ask GameAtlas couldn’t apply · {criteria.unsupported.join(' · ')}</p>
          )}
          {result.message && <p className="status-box" role="status">{result.message}</p>}
          <div className="game-grid">
            {result.items.map((game) => (
              <article className="game-card" key={game.id}>
                <a className="game-link" href={`/games/igdb/${game.id}`}>
                  <Cover url={game.cover_url} title={game.name} />
                  <h3>{game.name}</h3>
                </a>
                <p>{game.reasons.join(' · ')}</p>
              </article>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
