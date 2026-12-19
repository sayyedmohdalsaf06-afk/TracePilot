# TracePilot

A local incident investigation application for software engineers. TracePilot gathers service health and log evidence from a fictional checkout service and can use Gemini to select permitted checks and produce a human-reviewable report.

## Try the investigation workflow

[Open the interactive demo](https://tracepilot-checkout-lab.praiseworthypitch512.chatgpt.site) · [Verification runs](https://github.com/sayyedmohdalsaf06-afk/TracePilot/actions)

Open **Orders fail at the final checkout step** in the scripted build. Follow E2 to the database check, compare it with E3, then save a review. The Evaluation page counts reviewer decisions separately from execution failures. Download the JSON record to see exactly what informed the report.

| Mode | Evidence and reports | Review storage |
|---|---|---|
| Local | DemoShop with optional Gemini tool selection and backend safeguards | PostgreSQL |
| Static demo | Five scripted examples, no API calls to Gemini | Current browser tab |

The local API has no authentication and uses one shared simulator. Keep it on localhost. Only the static sample bundle is intended for sharing.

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

## Verification

Run `python benchmark.py` for the five offline cases. In web, run `npm test` and `npm run build`. To generate a standalone demo with the Python environment active, run `npm run build:sample`, then `python -m http.server 8080 --bind 127.0.0.1 --directory dist`. Open [the sample dashboard](http://127.0.0.1:8080). The two builds replace the same output directory.

In a [live development benchmark](docs/RELEASE.md#live-benchmark), all five simulated cases passed structural checks. Gemini wrote two reports and backend safeguards produced three. Evidence review flagged an overconfident diagnosis.

See [release checks and limitations](docs/RELEASE.md) for live evaluation, screenshots and deployment.

## SlotSync connection

The local SlotSync connection collects a workshop endpoint check, probe history and filtered Docker access records. Gemini can suggest follow-up checks for a saved evidence snapshot. Follow the [connection guide](docs/V2_PHASE1.md) and [investigation guide](docs/V2_PHASE2.md). The local report, review and export were exercised with Gemini on the target Mac.

## Feedback and comparison

Review SlotSync investigations, propose guidance from revision notes, and compare it against the original instructions on prepared development and reserved cases. A person decides whether to activate guidance. The public demonstration simulates this workflow without provider calls. See the [evaluation guide](docs/EVALUATION.md) and [demo guide](docs/DEMO.md).

## Local endpoint connections

The local Connections page can test, save and collect status evidence from a loopback HTTP endpoint. It does not read response bodies or diagnose causes. See [local endpoint connections](docs/CONNECTIONS.md) for scope and limitations. The API remains single-user and must be kept on localhost.

## Documentation

- [Project brief and feasibility](docs/PROJECT_BRIEF.md)
- [Product and software requirements](docs/REQUIREMENTS.md)
- [Architecture, data and API design](docs/ARCHITECTURE.md)
- [Test and evaluation plan](docs/TEST_PLAN.md)
- [Roadmap, backlog and risks](docs/ROADMAP.md)
- [Phase 1 verification](PHASE1.md)
- [Phase 2 design and verification](PHASE2.md)
