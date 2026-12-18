# TracePilot

> Draft planning documents for an AI-assisted software incident investigation application.

TracePilot is a proposed web application that helps developers inspect service health and logs, collect evidence and review a Gemini-generated incident report. V1 will use a controlled DemoShop environment and read-only investigation tools.

**Status:** planning drafts and first DemoShop milestone. The agent, dashboard, PostgreSQL integration and other incident scenarios are not yet implemented.

## Project documentation

- [Project brief and feasibility](docs/PROJECT_BRIEF.md)
- [Product and software requirements](docs/REQUIREMENTS.md)
- [Architecture, data and API design](docs/ARCHITECTURE.md)
- [Test and evaluation plan](docs/TEST_PLAN.md)
- [Roadmap, backlog and risks](docs/ROADMAP.md)

These documents are drafts and will evolve during development. V2 proposes one connection to an application the owner controls. Later versions explore team workflows and other integrations.

## Run the first DemoShop milestone

From the repository root with Python 3.10 or later:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m uvicorn demoshop.main:app --reload
```

Open http://127.0.0.1:8000/docs to exercise the API. Select `database_failure` with POST /demo/scenario, call POST /checkout, then inspect GET /health and GET /logs. Reset with scenario `healthy`. All data and failures are simulated; state is in memory and resets on restart. Use a single local process for this milestone.

Run `python -m pytest -q` after installing dependencies. The two test functions passed when invoked directly in the development environment. Pytest itself, Gemini, PostgreSQL and the target Mac were not verified there.
