# TracePilot

A local incident investigation application for software engineers. TracePilot gathers service health and log evidence from a fictional checkout service and can use Gemini to select permitted checks and produce a human-reviewable report.

## Status

V1 Phase 1 is locally verified on macOS with PostgreSQL. Phase 2 is locally verified with Gemini 3.1 Flash-Lite, model-generated reports, a deterministic insufficient-evidence safeguard and PostgreSQL persistence. The Phase 2 offline suite passed; report quality still requires human review. Phase 3 adds a React dashboard, evidence inspection, reviewer notes and evaluation summaries. All incidents and service data are simulated.

## Run locally

Requires Python, Docker Desktop (for PostgreSQL), and a Gemini API key only for agent mode.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
docker compose up -d
export DATABASE_URL="postgresql+psycopg://tracepilot:local-only@localhost:5433/tracepilot"
alembic upgrade head
python -m pytest -q
uvicorn tracepilot.main:app --reload
```

- [TracePilot API](http://127.0.0.1:8000/docs)
- [DemoShop API](http://127.0.0.1:8000/demo/docs)

Select a simulated scenario in DemoShop, call checkout, and create an investigation in TracePilot. The default collection mode needs no provider. For agent mode, see [Phase 2 setup and contract](PHASE2.md). Run locally in a single process. Never send real customer data or credentials to the demo.

## Dashboard

Use the same server shell for DATABASE_URL, GEMINI_API_KEY and GEMINI_MODEL. Set them before starting Uvicorn. Evidence-only mode works without Gemini. Upgrade existing databases with `alembic upgrade head` before starting the API.

In a second terminal, from the repository root, use Node 24 (tested) with npm.

```bash
cd web
npm ci
npm run dev
```

Open [TracePilot](http://127.0.0.1:5173). Choose **New investigation** to run a simulated checkout. Select **Use current evidence** to preserve the current demo logs. See [Dashboard and evaluation](docs/DASHBOARD.md) for review instructions and limitations.

## Documentation

- [Project brief and feasibility](docs/PROJECT_BRIEF.md)
- [Product and software requirements](docs/REQUIREMENTS.md)
- [Architecture, data and API design](docs/ARCHITECTURE.md)
- [Test and evaluation plan](docs/TEST_PLAN.md)
- [Roadmap, backlog and risks](docs/ROADMAP.md)
- [Phase 1 verification](PHASE1.md)
- [Phase 2 design and verification](PHASE2.md)
