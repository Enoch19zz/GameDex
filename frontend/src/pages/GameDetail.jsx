import { Cover, RequestState } from '../components/CatalogueUI.jsx'
import useCatalogue from '../hooks/useCatalogue.js'
import { formatDate, linkTo } from '../services/catalogue.js'

function CreditList({ companies, role }) {
  const names = companies.filter((company) => company[role]).map((company) => company.name)
  return names.length ? names.join(', ') : 'Unknown'
}

function RelatedGames({ title, games }) {
  if (!games?.length) return null
  return (
    <section className="shelf" aria-label={title}>
      <div className="section-heading"><h2>{title}</h2></div>
      <ul className="related-games">
        {games.map((game) => (
          <li key={game.id}><a className="chip" href={`/games/igdb/${game.id}`}>{game.name}</a></li>
        ))}
      </ul>
    </section>
  )
}

function Suggestions({ games }) {
  if (!games?.length) return null

  return (
    <section className="shelf" aria-label="You might like">
      <div className="section-heading"><h2>You might like</h2></div>
      <ul className="game-grid">
        {games.map((game) => (
          <li key={game.id} className="game-card">
            <a className="game-link" href={`/games/igdb/${game.id}`}>
              <Cover url={game.cover_url} title={game.name} />
              <h3>{game.name}</h3>
            </a>
          </li>
        ))}
      </ul>
    </section>
  )
}

const languageColumns = [
  { label: 'Interface', types: ['interface'] },
  { label: 'Full audio', types: ['audio', 'full audio'] },
  { label: 'Subtitles', types: ['subtitles'] },
]

function LanguageTable({ languages }) {
  if (!languages?.length) return null

  return (
    <section className="shelf" aria-labelledby="languages-heading">
      <div className="section-heading"><h2 id="languages-heading">Supported languages</h2></div>
      <div className="language-table-frame">
        <table className="language-table" aria-labelledby="languages-heading" aria-describedby="language-table-note">
          <thead>
            <tr>
              <th scope="col">Language</th>
              {languageColumns.map(({ label }) => <th key={label} scope="col">{label}</th>)}
            </tr>
          </thead>
          <tbody>
            {languages.map(({ language, support_types: supportTypes }) => {
              const reportedTypes = supportTypes.map((type) => type.trim().toLowerCase())
              return (
                <tr key={language}>
                  <th scope="row">{language}</th>
                  {languageColumns.map(({ label, types }) => {
                    const supported = types.some((type) => reportedTypes.includes(type))
                    return (
                      <td key={label}>
                        <span aria-hidden="true" className={supported ? 'language-check' : undefined}>
                          {supported ? '✓' : '—'}
                        </span>
                        <span className="sr-only">{supported ? 'Supported' : 'Not listed'}</span>
                      </td>
                    )
                  })}
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      <p id="language-table-note" className="language-table-note">A dash means IGDB does not list support.</p>
    </section>
  )
}

export default function GameDetail({ id, live }) {
  const request = useCatalogue(`${live ? '/igdb' : ''}/games/${id}`)
  const game = request.data
  const extras = useCatalogue(game?.igdb_id ? `/igdb/games/${game.igdb_id}/extras` : null)
  const additional = extras.data
  return (
    <div className="inner-page detail-page">
      <a href="/games" className="back-link">← Game catalogue</a>
      {!game && <h1 className="detail-state-heading">Game details</h1>}
      <RequestState request={request} />
      {game && (
        <>
          <section className="detail-summary">
            <Cover url={game.cover_url} title={game.name} eager />
            <div>
              <h1>{game.name}</h1>
              {game.game_type && <span className="game-type-badge">{game.game_type}</span>}
              <p className="detail-date">{formatDate(game.first_release_date)}</p>
              {game.rating != null && (
                <p className="detail-rating">
                  <strong>★ {Math.round(game.rating)}</strong> / 100 IGDB rating
                  {game.rating_count > 0 && (
                    <span> · {game.rating_count.toLocaleString('en-AU')} {game.rating_count === 1 ? 'rating' : 'ratings'}</span>
                  )}
                </p>
              )}
              <p className="game-summary">{game.summary || 'A description is unavailable for this game.'}</p>
              <dl className="game-facts">
                <div>
                  <dt>Platforms</dt>
                  <dd>{game.platforms.length ? game.platforms.map((platform) => (
                    <a className="chip" key={platform.id} href={linkTo('/games', { platform_id: platform.igdb_id ?? platform.id })}>
                      {platform.name}
                    </a>
                  )) : 'Unknown'}</dd>
                </div>
                <div>
                  <dt>Genres</dt>
                  <dd>{game.genres.length ? game.genres.map((genre) => (
                    <a className="chip" key={genre.id} href={linkTo('/games', { genre_id: genre.igdb_id ?? genre.id })}>{genre.name}</a>
                  )) : 'Unknown'}</dd>
                </div>
                {additional?.game_modes?.length > 0 && (
                  <div><dt>Play modes</dt><dd>{additional.game_modes.map((mode) => mode.name).join(', ')}</dd></div>
                )}
                {additional?.age_ratings.length > 0 && (
                  <div>
                    <dt>Age ratings</dt>
                    <dd>{additional.age_ratings.map(({ organization, rating }) => (
                      <span className="chip" key={`${organization}-${rating}`}>{organization} {rating}</span>
                    ))}</dd>
                  </div>
                )}
                <div><dt>Developer</dt><dd><CreditList companies={game.companies} role="developer" /></dd></div>
                <div><dt>Publisher</dt><dd><CreditList companies={game.companies} role="publisher" /></dd></div>
              </dl>
            </div>
          </section>
          {additional?.links.length > 0 && (
            <section className="shelf" aria-label="Official links">
              <div className="section-heading"><h2>Official links</h2></div>
              <div className="official-links">
                {additional.links.map(({ label, url }) => (
                  <a className="button button-outline" key={url} href={url} target="_blank" rel="noreferrer">
                    {label} <span aria-hidden="true">↗</span>
                  </a>
                ))}
              </div>
            </section>
          )}
          {extras.error && <RequestState request={extras} />}
          {(game.screenshots.length > 0 || additional?.trailers.length > 0) && (
            <div className="game-media">
              {game.screenshots.length > 0 && (
                <section className="shelf" aria-label="Screenshots">
                  <div className="section-heading"><h2>Screenshots</h2></div>
                  <div className="screenshot-grid">
                    {game.screenshots.map((url, index) => (
                      <a href={url} key={`${url}-${index}`}>
                        <img src={url} alt={`${game.name} screenshot ${index + 1}`} loading="lazy"
                          onError={(event) => { event.currentTarget.closest('a').hidden = true }} />
                      </a>
                    ))}
                  </div>
                </section>
              )}
              {additional?.trailers.length > 0 && (
                <section className="shelf" aria-label="Trailers">
                  <div className="section-heading"><h2>Trailers</h2></div>
                  <div className="screenshot-grid">
                    {additional.trailers.map((trailer, index) => (
                      <a className="trailer-card" key={trailer.video_id}
                        href={`https://www.youtube.com/watch?v=${trailer.video_id}`}
                        target="_blank" rel="noreferrer">
                        <div className="trailer-preview">
                          <img src={`https://i.ytimg.com/vi/${trailer.video_id}/hqdefault.jpg`}
                            alt="" loading="lazy" onError={(event) => { event.currentTarget.hidden = true }} />
                          <span aria-hidden="true">▶</span>
                        </div>
                        <span>{trailer.title} {additional.trailers.length > 1 ? index + 1 : ''}</span>
                      </a>
                    ))}
                  </div>
                </section>
              )}
            </div>
          )}
          <RelatedGames title="Expansions and DLC" games={additional?.expansions} />
          <LanguageTable languages={additional?.supported_languages} />
          <Suggestions games={additional?.similar_games} />
          {game.release_dates.length > 0 && (
            <section className="shelf" aria-label="Platform release dates">
              <div className="section-heading"><h2>Platform release dates</h2></div>
              <ul className="release-list">
                {game.release_dates.map((release) => (
                  <li key={release.id}>
                    <span>{release.platform?.name || 'Platform unknown'}</span>
                    <span>{release.label || formatDate(release.release_date, 'Date to be announced')}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </div>
  )
}
