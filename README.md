# TicketHound

NBA ticket discovery, built one phase at a time.

**Phase 0** starts the stack and a health check. The UI has one page. It shows `DEMO` or `UNAVAILABLE`. There is no game list and no marketplace call.

Read [docs/phase-0.md](docs/phase-0.md) for the request path and what to be able to explain.

## Run

Mac or Windows, with Docker Desktop:

```bash
cp .env.example .env
docker compose -f compose.bridge.yaml up --build
```

Linux:

```bash
cp .env.example .env
docker compose up --build
```

- UI: http://127.0.0.1:43123
- API: http://127.0.0.1:8000/api/v1/health

The Postgres password in `.env.example` is for this local stack only.

## Tests

```bash
pip install -r services/api/requirements-dev.txt
ruff check services/api && ruff format --check services/api
pytest
```

From `apps/web`: `npm ci`, then `npm run typecheck` and `npm run build`.
