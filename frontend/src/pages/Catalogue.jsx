import { useEffect, useState } from 'react'
import { GameGrid, Pagination, RequestState, SearchForm } from '../components/CatalogueUI.jsx'
import UpcomingCalendar, { calendarMonth } from './UpcomingCalendar.jsx'
import useCatalogue from '../hooks/useCatalogue.js'
import { linkTo } from '../services/catalogue.js'

const sortOptions = [
  ['title:asc', 'Title A–Z'],
  ['title:desc', 'Title Z–A'],
  ['rating:desc', 'Highest rated'],
  ['rating:asc', 'Lowest rated'],
  ['release_date:desc', 'Newest first'],
  ['release_date:asc', 'Oldest first'],
]

const facetGroups = [
  ['Genre', 'genres', 'genre_id'],
  ['Platform', 'platforms', 'platform_id'],
  ['Developer', 'developers', 'developer_id'],
  ['Publisher', 'publishers', 'publisher_id'],
  ['Game type', 'game_types', 'game_type_id'],
]

const facetPreviewCount = 8

function FacetGroup({ label, group, name, options, selected, update }) {
  const [term, setTerm] = useState('')
  const [expanded, setExpanded] = useState(false)
  const searchable = ['developer_id', 'publisher_id'].includes(name) && options.length > facetPreviewCount
  const searchTerm = term.trim().toLocaleLowerCase()
  const selectedOptions = searchable ? options.filter((option) => selected.includes(String(option.id))) : []
  const matching = searchable ? options.filter((option) =>
    !selected.includes(String(option.id)) && option.name.toLocaleLowerCase().includes(searchTerm),
  ) : options
  const preview = searchable && !expanded ? matching.slice(0, facetPreviewCount) : matching
  const visible = [...selectedOptions, ...preview]

  return (
    <fieldset className="facet-group">
      <legend>{label}</legend>
      {searchable && (
        <label className="field facet-search">
          <span className="sr-only">Search {group}</span>
          <input type="search" value={term} placeholder={`Search ${group}`}
            onChange={(event) => { setTerm(event.target.value); setExpanded(false) }} />
        </label>
      )}
      {visible.length > 0 && (
        <div className="facet-options">
          {visible.map((option) => {
            const value = String(option.id)
            const checked = selected.includes(value)
            return (
              <label className="facet-option" key={value}>
                <input type="checkbox" checked={checked} onChange={() => update({
                  [name]: checked ? selected.filter((id) => id !== value) : [...selected, value],
                })} />
                <span>{option.name}</span>
              </label>
            )
          })}
        </div>
      )}
      {!matching.length && (!selectedOptions.length || searchTerm) && <p>No matching {group}.</p>}
      {searchable && matching.length > facetPreviewCount && (
        <button className="clear-link facet-toggle" type="button" aria-expanded={expanded}
          onClick={() => setExpanded((current) => !current)}>
          {expanded ? `Show fewer ${group}` : `Show all ${matching.length} ${searchTerm ? 'matches' : group}`}
        </button>
      )}
    </fieldset>
  )
}

function FacetPanel({ search, filters, update }) {
  const request = useCatalogue(search.trim() ? linkTo('/igdb/games/facets', { search }) : null)
  const hasFilters = filters.genre_id.length || filters.platform_id.length || filters.developer_id.length
    || filters.publisher_id.length || filters.game_type_id.length || filters.developer || filters.release_year

  return (
    <aside className="facet-panel" aria-label="Catalogue filters">
      <div className="facet-heading">
        <h2>Filters</h2>
        {Boolean(hasFilters) && (
          <button className="clear-link" type="button" onClick={() => update({
            genre_id: [], platform_id: [], developer_id: [], publisher_id: [], game_type_id: [], developer: '', release_year: '',
          })}>Clear filters</button>
        )}
      </div>
      {!search.trim() && <p>Search for a game title to see matching filters.</p>}
      <RequestState request={request} />
      {request.data && facetGroups.map(([label, group, name]) => (
        <FacetGroup key={name} {...{ label, group, name, update }}
          options={request.data[group]} selected={filters[name]} />
      ))}
      {request.data && request.data.release_years.length > 0 && (
        <label className="field facet-year">
          Release year
          <select value={filters.release_year} onChange={(event) => update({ release_year: event.target.value })}>
            <option value="">Any year</option>
            {filters.release_year && !request.data.release_years.includes(Number(filters.release_year)) && (
              <option value={filters.release_year}>{filters.release_year}</option>
            )}
            {request.data.release_years.map((year) => <option key={year} value={year}>{year}</option>)}
          </select>
        </label>
      )}
    </aside>
  )
}

function UpcomingFilters({ platformId, includeUndated, calendar, update }) {
  const platforms = useCatalogue('/platforms')
  return (
    <>
      <div className="filters">
        <label className="field">
          Platform
          <select value={platformId} disabled={!platforms.data}
            onChange={(event) => update({ platform_id: event.target.value })}>
            <option value="">{platforms.loading ? 'Loading…' : 'All platforms'}</option>
            {platforms.data?.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </select>
        </label>
        {!calendar && (
          <label className="field">
            Release dates
            <select value={includeUndated} onChange={(event) => update({ include_undated: event.target.value })}>
              <option value="true">All release dates</option>
              <option value="false">Announced only</option>
            </select>
          </label>
        )}
        <button className="clear-link" type="button"
          onClick={() => update({ platform_id: '', include_undated: 'true' })}>Reset</button>
      </div>
      {platforms.error && <RequestState request={platforms} />}
    </>
  )
}

export default function Catalogue({ upcoming = false, query: initialQuery }) {
  const [query, setQuery] = useState(initialQuery)
  useEffect(() => {
    const readLocation = () => setQuery(new URLSearchParams(window.location.search))
    window.addEventListener('popstate', readLocation)
    return () => window.removeEventListener('popstate', readLocation)
  }, [])

  const calendar = upcoming && query.get('view') === 'calendar'
  const month = calendar ? calendarMonth(query.get('month')) : ''
  const collection = upcoming ? null : query.get('collection')
  const curated = collection === 'popular' || collection === 'recent'
  const path = upcoming ? '/upcoming' : '/games'
  const title = upcoming ? 'Upcoming releases'
    : collection === 'popular' ? 'Popular games'
    : collection === 'recent' ? 'Recent releases'
    : 'Game catalogue'
  const search = query.get('search') || ''
  const platformId = query.get('platform_id') || ''
  const year = query.get('release_year') || ''
  const requestedSort = query.get('sort_by') || 'title:asc'
  const sorting = sortOptions.some(([value]) => value === requestedSort) ? requestedSort : 'title:asc'
  const [sort, order] = sorting.split(':')
  const includeUndated = query.get('include_undated') === 'false' ? 'false' : 'true'
  const catalogueFilters = {
    search,
    platform_id: query.getAll('platform_id'),
    genre_id: query.getAll('genre_id'),
    developer_id: query.getAll('developer_id'),
    publisher_id: query.getAll('publisher_id'),
    game_type_id: query.getAll('game_type_id'),
    developer: query.get('developer') || '',
    release_year: year,
  }
  const viewFilters = upcoming
    ? { platform_id: platformId, include_undated: includeUndated, view: calendar ? 'calendar' : '', month }
    : curated ? { collection }
    : { ...catalogueFilters, sort_by: sorting }
  const apiFilters = upcoming ? { platform_id: platformId, include_undated: includeUndated }
    : curated ? {} : { ...catalogueFilters, sort, order }
  const live = !upcoming && !curated && Object.values(catalogueFilters).some(
    (value) => Array.isArray(value) ? value.length > 0 : Boolean(value.trim()),
  )
  const endpoint = upcoming ? '/games/upcoming'
    : curated ? `/games/${collection}`
    : live ? '/igdb/games' : '/games'
  const request = useCatalogue(calendar ? null : linkTo(endpoint, { ...apiFilters, page: query.get('page'), page_size: 18 }))
  const data = request.data

  function update(filters) {
    const url = linkTo(path, { ...viewFilters, ...filters })
    if (url === window.location.pathname + window.location.search) return
    window.history.pushState(null, '', url)
    setQuery(new URLSearchParams(window.location.search))
  }

  return (
    <div className="inner-page">
      <div className="page-heading">
        <h1>{title}</h1>
        <p role="status">
          {data && `${data.total.toLocaleString('en-AU')} ${data.total === 1 ? 'game' : 'games'}${live ? ' on IGDB' : ''}`}
        </p>
      </div>
      {!upcoming && (
        <nav className="collection-nav" aria-label="Game collections">
          <a href="/games" aria-current={!curated ? 'page' : undefined}>All games</a>
          <a href="/games?collection=popular" aria-current={collection === 'popular' ? 'page' : undefined}>Popular</a>
          <a href="/games?collection=recent" aria-current={collection === 'recent' ? 'page' : undefined}>Recent</a>
        </nav>
      )}
      {upcoming && (
        <>
          <nav className="collection-nav" aria-label="Upcoming release views">
            <a href={linkTo(path, { platform_id: platformId, include_undated: includeUndated })}
              aria-current={!calendar ? 'page' : undefined}>List</a>
            <a href={linkTo(path, { ...viewFilters, view: 'calendar' })}
              aria-current={calendar ? 'page' : undefined}>Calendar</a>
          </nav>
          <UpcomingFilters {...{ platformId, includeUndated, calendar, update }} />
        </>
      )}
      {calendar && <UpcomingCalendar key={month} {...{ month, platformId, update }} />}
      {!calendar && (
        <div className={!upcoming && !curated ? 'catalogue-layout' : undefined}>
          {!upcoming && !curated && <FacetPanel {...{ search, filters: catalogueFilters, update }} />}
          <section className="catalogue-results" aria-label="Game results">
            {!upcoming && !curated && (
              <div className="catalogue-toolbar">
                <SearchForm value={search} variant="catalogue" />
                {!search.trim() && (
                  <label className="field field-year">
                    Release year
                    <input key={year} type="number" min="1" max="9999" defaultValue={year} placeholder="Any year"
                      onBlur={(event) => {
                        if (event.target.validity.valid && event.target.value !== year) {
                          update({ release_year: event.target.value })
                        }
                      }}
                      onKeyDown={(event) => { if (event.key === 'Enter') event.currentTarget.blur() }} />
                  </label>
                )}
                <label className="field">
                  Sort by
                  <select value={sorting} onChange={(event) => update({ sort_by: event.target.value })}>
                    {sortOptions.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                  </select>
                </label>
              </div>
            )}
            <RequestState request={request} empty={data?.items.length === 0}
              emptyMessage={data?.total ? 'This page has no results.' : 'No games match your filters.'} />
            {data?.items.length > 0 && <GameGrid items={data.items} upcoming={upcoming} live={live} />}
            {data && <Pagination path={path} filters={viewFilters} {...data} />}
          </section>
        </div>
      )}
    </div>
  )
}
