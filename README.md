# GameAtlas

GameAtlas is a portfolio project about finding games worth playing. I wanted to make it easy to look up a game, see which platforms it supports, and check things like languages and play modes before deciding what to play next.

## What you can do

- **Find a game by title.** The Catalogue builds its filters from the search results. For example, search for Pokémon, then narrow the list by developer, publisher, platform, or release year.
- **Check the details.** Game pages bring together cover art, release dates, ratings, language support, expansions, and store links when IGDB lists them.
- **See what’s coming out.** Upcoming shows the next 100 distinct games with a specific release day, in date order. Switch between a list and a calendar, or filter the results by platform.
- **Describe a game you want to play.** Ask GameAtlas is an optional experiment with a small language model running locally. It turns a request into filters and checks the matches against IGDB.

The frontend uses React and Vite. FastAPI serves the API, PostgreSQL stores the imported catalogue, and IGDB supplies live search and release data. The homepage starts with a sample of about 200 games. Title searches and the Upcoming page can find games outside that sample.

## Current limitations

- **IGDB coverage varies.** Some games have incomplete credits, language information, or platform dates. GameAtlas can only show the details available in the source.
- **Upcoming is a short list.** It covers up to 100 games with a specific release day. If many games are due in the same week, later months can look empty. Release dates may change.
- **Ask GameAtlas understands a limited set of requests.** It can misread an ambiguous title or miss part of a request. The interpreted filters are shown above the results so you can see what was applied.
- **The app runs locally today.** Public hosting is still pending. Game pages show ratings and store links where available. Written reviews, live prices, and user accounts aren’t available yet.

## What I’d build next

First, I’d get a public demo running and check how search and the calendar behave outside my local setup. After that, I’d like to add side-by-side game comparison and a release watchlist with calendar export. Australian price history would be a larger project for later, once I have a reliable pricing source.

## Local setup

Use Node.js 22.12 or newer, npm, and Python 3.11 or newer. Run the commands from the repository root unless specified otherwise.

Start the backend in one terminal.

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --reload --reload-dir backend --host 127.0.0.1 --port 8000
```

Start the frontend in a second terminal.

```sh
cd frontend
npm ci
npm run dev
```

Open [GameAtlas](http://localhost:5173). The homepage shows popular games, recent releases, and upcoming titles when the catalogue has been loaded. FastAPI also provides [interactive API documentation](http://127.0.0.1:8000/docs).

## How the connection works

React sends requests such as `/api/games` to Vite during local development. Vite forwards them to FastAPI, so the browser can use one origin for the page and its data.

The proxy defaults to `http://127.0.0.1:8000`. If you run FastAPI at a different address, copy `.env.example` to `.env` in the repository root, edit `API_PROXY_TARGET`, and restart Vite. Vite reads this setting in its server configuration. The proxy applies during local development.

## Verify the setup

With both servers running, execute these commands from the repository root.

```sh
curl --fail http://127.0.0.1:8000/api/health
curl --fail http://localhost:5173/api/health
npm --prefix frontend run build
```

Both requests should return `{"status":"ok"}`. To check the error and recovery flow, stop FastAPI and reload the page. After a catalogue error appears, restart FastAPI and select **Retry** on the affected section.

## Load the local game catalogue

Start PostgreSQL and create a dedicated database if you are setting up on a new machine.

```sh
createdb -h 127.0.0.1 gameatlas
cp .env.example .env
```

Use the copy command only when creating a new `.env` file. Set `DATABASE_URL` to your local PostgreSQL connection string. For example, with a local role named `your_user` and passwordless local access, use `postgresql+psycopg://your_user@127.0.0.1:5432/gameatlas`. For password authentication, add the URL-encoded password after the username, followed by `@` and the host.

Register a Twitch application and enter its client ID and secret as `IGDB_CLIENT_ID` and `IGDB_CLIENT_SECRET` in your local `.env`. The importer exchanges them for a Twitch application access token at runtime. [IGDB authentication documentation](https://api-docs.igdb.com/#authentication)

Run the migration and import from the repository root.

```sh
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
alembic upgrade head
PYTHONPATH=backend python -m app.services.import_games
psql -h 127.0.0.1 -d gameatlas -c 'SELECT count(*) FROM games;'
```

The default import targets 200 games, using released games with the most ratings and a smaller sample of upcoming titles. Use `--limit 10` for a small trial. PostgreSQL uses unique IGDB IDs to refresh records in place. The import saves games and their related records in one transaction, so a failed batch rolls back. Missing dates stay nullable and any date label from IGDB is stored alongside the date.

Install the test dependencies and run the HTTP unit tests from the repository root.

```sh
python -m pip install -r backend/requirements-test.txt
PYTHONPATH=backend python -m unittest discover -s backend/tests -v
```

To run the PostgreSQL integration test as well, supply `DATABASE_URL` for a fresh, disposable PostgreSQL database, run `alembic upgrade head` against it, and set `GAMEATLAS_TEST_DATABASE=1` when running the test command. The test writes fixture games to the supplied database.

## Browse the catalogue API

With FastAPI running, use [the interactive API docs](http://127.0.0.1:8000/docs) or run a request from a terminal.

```sh
curl --fail 'http://127.0.0.1:8000/api/games?search=portal&sort=rating&order=desc&page_size=5'
```

| Endpoint | Behavior |
|---|---|
| `GET /api/games` | Filter by `search`, `platform_id`, `genre_id`, or `release_year`. Sort by `title`, `rating`, or `release_date` with `order=asc\|desc`. |
| `GET /api/games/{game_id}` | Use a game ID from a list result to view details, credits, release dates, and screenshots. |
| `GET /api/games/popular` | Games with ratings, ordered by rating count. |
| `GET /api/games/recent` | Games already released, newest first. |
| `GET /api/games/upcoming` | Upcoming releases from the imported catalogue, used by the homepage. Supports `platform_id` and `include_undated=false`. |
| `GET /api/igdb/games/upcoming` | Up to 100 live IGDB games with a specific release day, shared by the Upcoming list and calendar. |
| `GET /api/platforms`, `GET /api/genres` | Look up the IDs used in catalogue filters. |

Paginated endpoints return `items`, `page`, `page_size`, and `total`. Pagination defaults to 20 items and permits up to 100 per page. The live Upcoming endpoint returns `items` and `platforms` in a single response. The list and calendar share a short cache.

### Live search and filters

The homepage and unfiltered catalogue use the local PostgreSQL sample. Search by title in the **Catalogue** to see the genres, platforms, developers, publishers, game types, and release years found in the matching games. Use the search boxes within Developer and Publisher to find names in longer lists. Checkboxes update results immediately. Selecting multiple options in one group matches any of those options. Selecting across groups matches each group. Developer options use developer credits. Results open live details even when the game is outside the local sample. The database stays at its imported size. Game pages show play modes, age ratings, supported languages, related games with cover art, trailers, and official links when IGDB has them.

The live endpoints use IGDB IDs. Get title-specific filter choices from `/api/igdb/games/facets?search=...`, and use a game ID from `/api/igdb/games` at `/api/igdb/games/{game_id}`. FastAPI keeps the existing credentials server-side and briefly caches IGDB results.

```sh
curl --fail --get 'http://127.0.0.1:8000/api/igdb/games' \
  --data-urlencode 'search=Final Fantasy' \
  --data 'platform_id=130'
```

## Run the production build

Install the backend requirements with Python 3.11 or newer and configure `DATABASE_URL`, `IGDB_CLIENT_ID`, and `IGDB_CLIENT_SECRET` in the host environment. Apply database migrations before starting the service. On a fresh database, run the catalogue import once after migrating.

```sh
npm --prefix frontend ci
npm --prefix frontend run build
source .venv/bin/activate
alembic upgrade head
python -m uvicorn app.production:app --app-dir backend --host 127.0.0.1 --port 8000
```

The production server serves the built frontend and FastAPI from the same origin, including direct links to game details and the calendar. Open [the production build locally](http://127.0.0.1:8000). On a public host, use its assigned interface and port and terminate HTTPS at the hosting platform. The application expects PostgreSQL and IGDB credentials only on the server.

## Ask GameAtlas

Ask GameAtlas uses a local Ollama model to interpret a request. FastAPI checks a shortlist of IGDB games and shows up to six matches. The prototype supports direct title lookup, platform, genre, language, and a named game you liked.

Run Ollama on the same computer as FastAPI and download the small model. [Ollama setup](https://docs.ollama.com/quickstart)

```sh
ollama pull qwen2.5:1.5b
```

Set `ASK_GAMEATLAS_MODEL=qwen2.5:1.5b` in your local `.env` and start GameAtlas. Open **Ask** in the navigation and use the example prompt to try it.

## Project documents

- [Requirements](docs/REQUIREMENTS.md)
- [Development roadmap](docs/ROADMAP.md)
