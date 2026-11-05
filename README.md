# Cove

A small professional network: profiles, a feed of people you are connected with, connection requests, and people search.

The browser talks to relative `/api` URLs. In development, Vite proxies those to the API. In production, one origin serves the Vite app and routes `/api` to FastAPI.

## Local setup

Postgres runs in Docker on host port `54329`.

```bash
docker compose up -d
```

API, from `backend/`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --port 8017
```

The app also migrates on startup. If the users table is empty, it loads a sample network. Outside `APP_ENV=development`, the process will not start unless `JWT_SECRET` is set. Local development can omit it and uses an ephemeral key, so sessions do not survive a restart. Do not commit a `.env` file.

Web app, from `frontend/`:

```bash
npm install
npm run dev
```

Vite listens on port `5184`. Open http://localhost:5184 and choose **Use sample account**. That signs you in as Maya Chen. Sample people are stored with random password hashes, and the plaintext is discarded, so there is no demo password.

## Tests

With Docker Postgres running:

```bash
cd backend
source .venv/bin/activate
pytest
```

Tests use a separate `cove_test` database and do not load the sample network.

## Production

`cursor-app.json` requests a Postgres database. The host provides `DATABASE_URL`. Set `JWT_SECRET` as a runtime secret before publishing (bind-app-secrets). `vercel.json` sends `/api` to the FastAPI service (`app.main:app`) and every other path to the Vite app.
