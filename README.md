# Deezy

Deezy is an AI job-hunt copilot. It tracks internship and job applications on a Kanban board, extracts requirements from a pasted job description, and scores how well your profile facts match — with evidence quotes that must appear verbatim in those facts. The original personal assistant remains available under **Assistant**.

[Open the app](https://deezy-indol.vercel.app)

## What week 1 includes

- Email and password accounts, with session cookies (JWT, HTTP-only).
- Application tracker: statuses `saved`, `applied`, `interview`, `offer`, `rejected`, plus deadline, location, URL and job description. Cards can be dragged between columns.
- Profile facts CRUD. New accounts are seeded from Beernelli Vishnu Vardhan's published resume. The seed does not invent experience. You can edit or delete any fact.
- Fit scoring: an LLM extracts structured requirements when `LLM_API_KEY` (or `OPENAI_API_KEY`) is set. The client is OpenAI-compatible (`LLM_BASE_URL`, `LLM_MODEL`), so Groq, OpenRouter, Ollama and similar hosts work. Without a key — or if the model fails — a labelled heuristic extractor is used so the demo and tests still run. Deterministic code then scores coverage, token similarity and stated years of experience (the model never produces the score). A quote is kept only if it is a verbatim substring of a profile fact.
- The conversation assistant from earlier work still runs at `/assistant`. Visitor workspace data for the assistant stays in this browser's local storage.

## Run locally

Python 3.10+ and Node 18+:

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cd deezy/interface/web
npm ci
npm run build
cd ../../..
# optional: copy .env.example to .env and set values
python -m deezy.interface.web.api
```

Open `http://127.0.0.1:8000`. For frontend development, run `npm run dev` in `deezy/interface/web` (Vite proxies `/api` to port 8000).

Without `DATABASE_URL`, the copilot uses a local SQLite file at `data/deezy_copilot.db`. Tables are created automatically on startup. For Postgres, set `DATABASE_URL` and run:

```sh
alembic upgrade head
```

## Configuration

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Postgres (or SQLite) URL for copilot data. Optional locally. |
| `DEEZY_AUTH_SECRET` | JWT signing secret. Required on Vercel. |
| `LLM_API_KEY` or `OPENAI_API_KEY` | Enables LLM requirement extraction. |
| `LLM_BASE_URL` | OpenAI-compatible base, default `https://api.openai.com/v1`. |
| `LLM_MODEL` | Default `gpt-4.1-mini`. |
| `DEEZY_COOKIE_SECURE` | Set `1` to mark auth cookies Secure outside Vercel. |
| `DEEZY_CORS_ORIGINS` | Extra CORS origins for the Vite dev server or another UI host. |

Assistant-specific variables (`OPENAI_API_KEY`, `DEEZY_AI_ENABLED`, `DEEZY_MODEL`, `DEEZY_WEB_SEARCH`) still apply to `/assistant`. See below.

## API

Interactive docs are at `/docs` when running locally.

| Method | Path | |
| --- | --- | --- |
| POST | `/api/copilot/auth/register`, `/login`, `/logout` | Email + password. Sets or clears the `deezy_token` cookie. |
| GET | `/api/copilot/auth/me` | Current user. |
| GET / POST / PATCH / DELETE | `/api/copilot/profile/facts` | Profile facts. |
| POST | `/api/copilot/profile/seed` | Load any missing built-in resume facts. |
| GET / POST / PATCH / DELETE | `/api/copilot/applications` | Application CRUD. |
| POST | `/api/copilot/applications/{id}/analyze` | Extract requirements and store a fit score. |
| GET | `/api/health` | Process health. |
| GET / POST | `/api/assistant/status`, `/respond`, `/approve` | Personal assistant. |

On Vercel the older shared-SQLite task API is disabled. The copilot and assistant routes stay enabled.

## Tests

```sh
pip install -r requirements-dev.txt
ruff check .
ruff format --check .
pytest
cd deezy/interface/web && npx tsc --noEmit && npm run build
```

Copilot tests cover scoring, verbatim quotes, auth, and user isolation. Assistant tests remain in `tests/test_assistant.py`. The web UI itself has no unit tests.

## Layout

```
deezy/copilot/          Auth, models, scoring, JD extraction, API
alembic/                Postgres/SQLite migrations
api/index.py            Vercel function entry
deezy/interface/web/    React + TypeScript + Tailwind UI
deezy/interface/web/assistant.py   Assistant (localStorage workspace)
```

## Production deploy

The existing Vercel project can serve this branch once these are set **in the Vercel project** (do not commit them):

1. A Neon (or other) Postgres database, then `DATABASE_URL`.
2. `DEEZY_AUTH_SECRET` — a long random string.
3. Optional: `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` for model-backed extraction.
4. Run `alembic upgrade head` once against that database (or let the first start call `create_all` if you accept that shortcut).

The public demo stays in heuristic mode until an LLM key is added. Do not enable a paid key on a fully public signup form without spending caps.

## Assistant (optional)

The `/assistant` workspace still uses the OpenAI Responses API when `DEEZY_AI_ENABLED=1` and `OPENAI_API_KEY` are set. Changes to files, tasks and memories need approval. See [LEGACY.md](LEGACY.md) for the older CLI and keyword planner, which are no longer the product path.
