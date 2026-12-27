import { GameGrid, RequestState, SearchForm } from '../components/CatalogueUI.jsx'
import useCatalogue from '../hooks/useCatalogue.js'

function Shelf({ title, more, request, upcoming = false }) {
  const items = request.data?.items
  return (
    <section className="shelf" aria-label={title}>
      <div className="section-heading">
        <h2>{title}</h2>
        <a href={more}>View all <span aria-hidden="true">↗</span></a>
      </div>
      <RequestState request={request} empty={items?.length === 0} />
      {items?.length > 0 && <GameGrid items={items} upcoming={upcoming} />}
    </section>
  )
}

export default function Home() {
  const popular = useCatalogue('/games/popular?page_size=6')
  const recent = useCatalogue('/games/recent?page_size=6')
  const upcoming = useCatalogue('/games/upcoming?page_size=6')
  const featured = popular.data?.items.reduce(
    (best, game) => !best || (game.rating ?? -1) > (best.rating ?? -1) ? game : best,
    null,
  )
  const detail = useCatalogue(featured ? `/games/${featured.id}` : null)

  return (
    <>
      <section className="hero">
        {detail.data?.screenshots[0] && (
          <img className="hero-image" src={detail.data.screenshots[0]} alt="" fetchPriority="high"
            onError={(event) => { event.currentTarget.hidden = true }} />
        )}
        <div className="hero-shade" />
        <div className="hero-content">
          <h1>Find your<br />next game<span>.</span></h1>
          <p>Explore games across platforms, revisit favourites, and see what’s coming next.</p>
          <SearchForm hero />
          <a className="hero-link" href="/games">Browse the catalogue <span aria-hidden="true">→</span></a>
        </div>
        {featured && <a className="hero-credit" href={`/games/${featured.id}`}>
          {featured.name} <span aria-hidden="true">↗</span>
        </a>}
      </section>
      <Shelf title="Popular games" more="/games?collection=popular" request={popular} />
      <Shelf title="Recent releases" more="/games?collection=recent" request={recent} />
      <Shelf title="Upcoming releases" more="/upcoming" request={upcoming} upcoming />
    </>
  )
}
