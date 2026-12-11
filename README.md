# GameAtlas

GameAtlas is a video game database and discovery project. The first phase provides a local React app and a FastAPI server with a connection check.

## Local setup

Use Node.js 22.12 or newer, npm, and Python 3.9 or newer. Run the commands from the repository root unless specified otherwise.

Start the backend in one terminal.

```sh
python3 -m venv .venv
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

Open [GameAtlas](http://localhost:5173). The page should say **Backend connected**. FastAPI also provides [interactive API documentation](http://127.0.0.1:8000/docs).

## How the connection works

React requests `/api/health` from the Vite development server. Vite forwards the request to FastAPI, and React uses the response to show the connection status. The browser uses a single origin, so this setup works without adding CORS middleware.

The proxy defaults to `http://127.0.0.1:8000`. If you run FastAPI at a different address, copy `.env.example` to `.env` in the repository root, edit `API_PROXY_TARGET`, and restart Vite. Vite reads this setting in its server configuration. The proxy applies during local development.

## Verify the setup

With both servers running, execute these commands from the repository root.

```sh
curl --fail http://127.0.0.1:8000/api/health
curl --fail http://localhost:5173/api/health
npm --prefix frontend run build
```

Both requests should return `{"status":"ok"}`. To check the error and recovery flow, stop FastAPI and reload the page. After **Backend unavailable** appears, restart FastAPI and select **Retry**.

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
| `GET /api/games/upcoming` | Future releases, earliest first, including later releases on other platforms. Supports `platform_id` and `include_undated=false`. |
| `GET /api/platforms`, `GET /api/genres` | Look up the IDs used in catalogue filters. |

Game lists return `items`, `page`, `page_size`, and `total`. Pagination defaults to 20 items and permits up to 100 per page. Upcoming results put undated games last and expose IGDB's date label and precision when available. The recent and upcoming lists use the current UTC date.

## Project documents

- [Requirements](docs/REQUIREMENTS.md)
- [Development roadmap](docs/ROADMAP.md)
