# OrchestratorHub

A unified web dashboard to monitor and control multiple bots/services
(Threads Bot, TG News Bot, TikTok Auto-Poster) from one place.

- **Backend**: FastAPI + SQLAlchemy (SQLite) + Docker SDK
- **Frontend**: React + Vite + TypeScript + TailwindCSS
- **Live updates**: WebSocket status broadcast + SSE log streaming
- **Auth**: single hardcoded user from environment variables

---

## Features

- Dashboard grid with one card per service: status badge
  (🟢 Running / 🔴 Stopped / 🟡 Error / ⚪ Unknown), last activity,
  last log line, Start/Stop/Restart, external-UI link.
- Global bar: "X/N services running", live/polling indicator.
- Auto-refresh via WebSocket (5s), polling fallback (10s).
- Service detail page: live color-coded log viewer (last 200 lines),
  controls, `.env` editor (secrets masked as `***`), 24h uptime chart,
  GitHub + external links.
- Toast notifications on every action.

---

## Project layout

```
orchestrator-hub/
├── backend/        FastAPI app (routers, services, models)
├── frontend/       React + Vite SPA
├── config.json     service definitions
├── Dockerfile      multi-stage: build frontend + serve from backend
├── docker-compose.yml
└── README.md
```

---

## Configuration

Services are defined in `config.json`. Each entry supports
`health_check_url`, `container_name`, `start/stop/restart/log` commands,
`external_url`, `repo_url`, and `env_file`.

Status logic:
1. If `health_check_url` is set → HTTP GET (200 = Running).
2. Else inspect the Docker container state.
3. Recent log lines containing `ERROR`/`CRITICAL` flip status to Error.

Orchestrator settings come from environment variables (see
`backend/.env.example`): `ORCH_USERNAME`, `ORCH_PASSWORD`,
`ORCH_SECRET_KEY`, `ORCH_POLL_INTERVAL`, `ORCH_HEALTH_TIMEOUT`,
`ORCH_COMPOSE_DIR`.

---

## Local development

### Backend

```bash
cd orchestrator-hub
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # macOS/Linux
pip install -r backend/requirements.txt

# optional: copy and edit credentials
copy backend\.env.example backend\.env

uvicorn backend.main:app --reload --port 8000
```

The backend works even without a reachable Docker daemon — health
checks fall back to HTTP / log commands and process controls fall
back to the configured shell commands.

### Frontend

```bash
cd orchestrator-hub/frontend
npm install
npm run dev          # http://localhost:5173 (proxies /api and /ws to :8000)
```

Default login: `admin` / `admin` (override via `ORCH_USERNAME` /
`ORCH_PASSWORD`).

---

## Production / Docker

The root `Dockerfile` builds the frontend and serves the static
bundle from the FastAPI backend on port **8000**.

```bash
cd orchestrator-hub

# set credentials (compose reads these)
set ORCH_USERNAME=admin
set ORCH_PASSWORD=strong-password
set ORCH_SECRET_KEY=some-long-random-string

docker compose up -d --build
```

Open http://localhost:8000.

The `orchestrator` service mounts the Docker socket so it can
start/stop sibling containers, and mounts the parent workspace at
`/workspace` so `docker-compose` fallback commands and `.env` edits
resolve correctly.

> The `threads_bot`, `tg_bot`, and `tiktok_poster` services build from
> sibling repositories expected next to `orchestrator-hub/`
> (`../threads_bot`, `../tg_bot`, `../tiktok_poster`). Comment out any
> service you have not cloned yet — the orchestrator UI still runs and
> will simply report those as Stopped/Unknown.

---

## API reference

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/login` | Sign in (sets session cookie) |
| POST | `/api/logout` | Sign out |
| GET  | `/api/me` | Current session |
| GET  | `/api/services` | All services + status |
| GET  | `/api/services/{id}/status` | One service status |
| POST | `/api/services/{id}/start` | Start |
| POST | `/api/services/{id}/stop` | Stop |
| POST | `/api/services/{id}/restart` | Restart |
| GET  | `/api/services/{id}/logs` | Last N log lines |
| GET  | `/api/services/{id}/logs/stream` | SSE live log stream |
| GET  | `/api/services/{id}/config` | Env vars (secrets masked) |
| PUT  | `/api/services/{id}/config` | Update `.env` |
| GET  | `/api/services/{id}/history` | Uptime samples (24h) |
| WS   | `/ws/status` | Status broadcast every `ORCH_POLL_INTERVAL`s |

All endpoints except `/api/login` require the session cookie.

---

## Notes

- Existing bots are **not** modified — the orchestrator manages them
  externally via Docker / their own HTTP APIs.
- Secrets (`*TOKEN*`, `*PASSWORD*`, `*SECRET*`, `*KEY*`, `*API*`) are
  masked in the config UI; submitting the mask leaves them unchanged.
