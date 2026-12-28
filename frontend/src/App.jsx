import { SearchForm } from './components/CatalogueUI.jsx'
import Ask from './pages/Ask.jsx'
import Catalogue from './pages/Catalogue.jsx'
import GameDetail from './pages/GameDetail.jsx'
import Home from './pages/Home.jsx'

const navigation = [
  ['/', 'Discover'],
  ['/games', 'Catalogue'],
  ['/upcoming', 'Upcoming'],
  ['/ask', 'Ask'],
]

export default function App() {
  const pathname = window.location.pathname.replace(/\/+$/, '') || '/'
  const query = new URLSearchParams(window.location.search)
  const game = pathname.match(/^\/games\/(igdb\/)?(\d+)$/)
  let page
  if (pathname === '/') page = <Home />
  else if (pathname === '/ask') page = <Ask />
  else if (pathname === '/games') page = <Catalogue query={query} />
  else if (pathname === '/upcoming') page = <Catalogue query={query} upcoming />
  else if (game) page = <GameDetail id={game[2]} live={Boolean(game[1])} />
  else page = <div className="inner-page"><h1>Page not found</h1><a href="/">Return to Discover</a></div>

  return (
    <>
      <a href="#main" className="skip-link">Skip to content</a>
      <header className="site-header">
        <div className="header-inner">
          <a href="/" className="wordmark"><span className="brand-mark" aria-hidden="true" />Game<span>Atlas</span></a>
          <nav className="site-nav" aria-label="Main navigation">
            {navigation.map(([path, label]) => (
              <a key={path} href={path}
                aria-current={pathname === path || (path === '/games' && game) ? 'page' : undefined}>
                {label}
              </a>
            ))}
          </nav>
          <SearchForm value={query.get('search') || ''} />
        </div>
      </header>
      <main id="main" className="main-content">{page}</main>
      <footer className="site-footer">
        <a href="/" className="wordmark">Game<span>Atlas</span></a>
        <p>Game data and imagery from <a href="https://www.igdb.com/">IGDB</a>.</p>
      </footer>
    </>
  )
}
