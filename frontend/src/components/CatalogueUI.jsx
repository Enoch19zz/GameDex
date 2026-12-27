import { useState } from 'react'
import { formatDate, linkTo } from '../services/catalogue.js'

export function Cover({ url, title, eager = false }) {
  const [failed, setFailed] = useState(false)

  return (
    <div className="cover">
      {url && !failed ? (
        <img src={url} alt={`Cover for ${title}`} loading={eager ? 'eager' : 'lazy'}
          decoding="async" onError={() => setFailed(true)} />
      ) : <span className="cover-placeholder">Cover unavailable</span>}
    </div>
  )
}

export function GameGrid({ items, upcoming = false, live = false }) {
  return (
    <div className="game-grid">
      {items.map((game) => (
        <article key={game.id} className="game-card">
          <a href={`/games/${live ? 'igdb/' : ''}${game.id}`} className="game-link">
            <Cover url={game.cover_url} title={game.name} />
            {game.rating != null && !upcoming && (
              <span className="card-rating" aria-label={`IGDB rating ${Math.round(game.rating)} out of 100`}>
                ★ {Math.round(game.rating)}
              </span>
            )}
            <h3>{game.name}</h3>
            {game.game_type && <span className="game-type-badge">{game.game_type}</span>}
          </a>
          <p>
            {upcoming
              ? game.upcoming_date_label || formatDate(game.upcoming_release_date, 'Date to be announced')
              : formatDate(game.first_release_date)}
          </p>
        </article>
      ))}
    </div>
  )
}

export function RequestState({ request, empty = false, emptyMessage = 'No games found.' }) {
  if (request.loading) {
    return <div className="status-box" role="status"><span className="spinner" />Loading catalogue…</div>
  }
  if (request.error) {
    return (
      <div className="status-box status-error" role="alert">
        <p>{request.error}</p>
        <button className="button button-outline" onClick={request.retry}>Retry</button>
      </div>
    )
  }
  if (empty) return <div className="status-box" role="status">{emptyMessage}</div>
  return null
}

export function Pagination({ path, filters, page, page_size: pageSize, total }) {
  const lastPage = Math.ceil(total / pageSize)
  if (lastPage <= 1 && page === 1) return null

  return (
    <nav className="pagination" aria-label="Results pages">
      {page > 1 && (
        <a className="button button-outline"
          href={linkTo(path, { ...filters, page: Math.min(page - 1, Math.max(lastPage, 1)) })}>
          ← Previous
        </a>
      )}
      <span>Page {page}{page <= lastPage && ` of ${lastPage}`}</span>
      {page < lastPage && (
        <a className="button button-outline" href={linkTo(path, { ...filters, page: page + 1 })}>Next →</a>
      )}
    </nav>
  )
}

export function SearchForm({ value = '', hero = false, variant = 'header' }) {
  const id = hero ? 'hero-search' : `${variant}-search`
  return (
    <form action="/games" method="get" role="search" className={id}>
      <label className="sr-only" htmlFor={id}>Search game titles</label>
      <span className="search-icon" aria-hidden="true" />
      <input id={id} name="search" type="search"
        maxLength={120} placeholder="Search games" defaultValue={value} />
      {(hero || variant === 'catalogue') && <button className="button button-primary" type="submit">Search</button>}
    </form>
  )
}
