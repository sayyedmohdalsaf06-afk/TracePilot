# TracePilot

TracePilot is a local incident investigation prototype for examining service observations, reviewing evidence-linked reports, and comparing proposed investigation guidance.

[Interactive demo](https://tracepilot-checkout-lab.praiseworthypitch512.chatgpt.site) · [Demo guide](docs/DEMO.md) · [Architecture](docs/ARCHITECTURE.md) · [Verification](https://github.com/sayyedmohdalsaf06-afk/TracePilot/actions)

## What it does

- Runs investigations against DemoShop's simulated checkout scenarios.
- Collects a workshop endpoint check, probe history and filtered access records from a local SlotSync instance.
- Tests and saves local HTTP endpoints and records their status and response time.
- Presents evidence, uncertainty and suggested checks alongside saved investigations.
- Records human reviews and compares original guidance with a proposed addition on prepared cases.

DemoShop can use a bounded Gemini tool-calling workflow. For SlotSync, the backend constructs the observation summary from collected evidence and Gemini suggests follow-up checks. A reviewer decides whether to activate proposed guidance.

| Experience | Data and model calls | Storage |
| --- | --- | --- |
| Local application | Simulated DemoShop scenarios, local SlotSync or local HTTP checks; optional Gemini requests | Configured local database |
| Public demo | Five scripted scenarios and a scripted comparison; no live Gemini calls | Current browser tab |

**Scope:** The API is a single-user local prototype without login or per-user isolation. Keep it bound to localhost. The hosted sample is suitable for sharing; do not send real customer information or secrets in issue descriptions or reviews.

## Local setup

Requirements: Python 3.13, Node.js 24, Docker with Compose, and npm. A Gemini API key and accessible model are needed only for model-backed investigations and comparisons.

In a terminal at the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
docker compose up -d
export DATABASE_URL="postgresql+psycopg://tracepilot:local-only@localhost:5433/tracepilot"
alembic upgrade head
```

For model-backed workflows, set `GEMINI_API_KEY` and `GEMINI_MODEL` in this terminal before starting the backend. Keep the key private and out of source files. The development runs used `gemini-3.1-flash-lite`; model access and quota depend on the provider account.

```bash
uvicorn tracepilot.main:app --reload
```

In a second terminal:

```bash
cd web
npm ci
npm run dev
```

Open [TracePilot](http://127.0.0.1:5173). The local [API documentation](http://127.0.0.1:8000/docs) describes request and response formats.

To inspect SlotSync, start a local SlotSync instance first. The dedicated integration defaults to `http://127.0.0.1:3000`; see the [SlotSync connection guide](docs/V2_PHASE1.md). The general [Connections page](docs/CONNECTIONS.md) collects endpoint evidence only.

## Review and evaluation

An investigation retains the issue, observations, report and review when available. Evidence references identify recorded checks; they do not independently prove a diagnosis. Reports may remain inconclusive when the evidence is insufficient.

The evaluation workflow can propose guidance from selected review notes, compare it against the baseline using the same prepared evidence, and save human assessments. The checks validate structure and observations; they do not establish the quality of suggestions. See [evaluation](docs/EVALUATION.md) for data, cost and interpretation limits.

## Verification

```bash
python -m pytest -q
python benchmark.py
cd web
npm test
npm run build
```

The offline benchmark uses prepared cases. Live provider checks require credentials and may incur usage or quota limits. See the [test plan](docs/TEST_PLAN.md) and [release notes](docs/RELEASE.md) for scope and recorded results.

## Documentation

- [Demo and live verification](docs/DEMO.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Dashboard workflow](docs/DASHBOARD.md)
- [Local endpoint connections](docs/CONNECTIONS.md)
- [SlotSync connection](docs/V2_PHASE1.md) and [report workflow](docs/V2_PHASE2.md)
- [Evaluation](docs/EVALUATION.md) and [test plan](docs/TEST_PLAN.md)
- [Project scope](docs/PROJECT_BRIEF.md), [requirements](docs/REQUIREMENTS.md), and [roadmap](docs/ROADMAP.md)
