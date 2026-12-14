# Phase 0

Phase 0 boots the repo. It does not show games or prices.

## What is running

```
Browser
  → Next.js apps/web          one page
    → FastAPI services/api    GET /api/v1/health
         → Postgres           SELECT 1
```

The page calls `NEXT_PUBLIC_API_BASE_URL` only. Nothing in `apps/web` names a marketplace.

`GET /api/v1/health` returns:

```json
{
  "data": { "status": "ok", "database": "ok", "demo_mode": true },
  "meta": {
    "data_status": "DEMO",
    "demo_mode": true,
    "warning": "Phase 0 has no ticket listings. DEMO names this running mode."
  }
}
```

`data_status` will later be `LIVE`, `CACHED`, `DEMO`, or `UNAVAILABLE`. Phase 0 returns `DEMO` when the database is up and `DEMO_MODE` is true. It returns `UNAVAILABLE` when Postgres is down or `DEMO_MODE` is off. It never returns `LIVE`, because there are no listings.

There is no schema yet. Postgres is only there so the health check is a real connection. The first table and Alembic arrive with the first data we store.

## Run

Docker Desktop:

```bash
cp .env.example .env
docker compose -f compose.bridge.yaml up --build
```

Linux:

```bash
cp .env.example .env
docker compose up --build
```

UI: http://127.0.0.1:43123  
Health: http://127.0.0.1:8000/api/v1/health  
OpenAPI: http://127.0.0.1:8000/docs

## What you should be able to explain

1. The browser talks to our API, on another port, so the API sends CORS headers for that origin.
2. `meta.data_status` is the label for where data came from. Right now the only "data" is the health check, and the label is DEMO because no provider exists.
3. `DEMO_MODE=false` does not turn on a live feed. It makes health say UNAVAILABLE.
4. Compose starts three containers: `db`, `api`, `web`.

## Not in this phase

Games, offers, Ticketmaster, price history, accounts, and a database schema.
