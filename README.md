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

## Project documents

- [Requirements](docs/REQUIREMENTS.md)
- [Development roadmap](docs/ROADMAP.md)
