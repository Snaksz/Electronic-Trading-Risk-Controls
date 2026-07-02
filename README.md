# Electronic Trading Risk Controls

A reference implementation of a **pre-trade and post-trade risk control layer**
for retail equity order flow. An order is checked against a configurable rules
engine before it is released to the market, and again against the resulting
position, producing an **ACCEPT / HOLD / REJECT** decision plus a surveillance
alert feed.

Built to mirror the responsibilities of an *Electronic Trading Risk Controls*
role on a trading desk: encoding limits, catching operational risk (fat-finger,
duplicates), enforcing regulatory/venue constraints (restricted lists, market
hours), and giving the desk visibility into every block.

## Risk checks implemented

| Check | Phase | Severity | What it catches |
|---|---|---|---|
| Max order size (shares & notional) | Pre-trade | BLOCK | Oversized single orders |
| Restricted symbols / accounts | Pre-trade | BLOCK | Halted / surveillance / non-tradable names |
| Price collar | Pre-trade | BLOCK | Limit price too far from reference (off-market) |
| Duplicate orders | Pre-trade | BLOCK | Same order re-sent within a short window (Redis) |
| Fat-finger | Pre-trade | WARN (HOLD) | Abnormal notional or qty vs. typical clip |
| Market-hours validation | Pre-trade | BLOCK / WARN | Orders outside regular trading hours |
| Account buying power | Pre-trade | BLOCK | Buys exceeding available buying power |
| Position limit (shares & notional) | Post-trade | BLOCK | Resulting position over the cap |
| Position flip | Post-trade | WARN (HOLD) | Unintended long↔short flip |

Decision logic: **any BLOCK → REJECTED**, else **any WARN → HELD** (desk
review), else **ACCEPTED**.

## Tech stack

- **Python 3.12 / FastAPI** — REST API and rules engine
- **PostgreSQL + SQLAlchemy** — accounts, symbols, positions, orders, alerts
- **Redis** — atomic duplicate-order detection (`SET NX EX`) and hot risk state
- **React + Vite** — order ticket, live risk decision, surveillance alert feed
- **Docker Compose** — one-command local stack

## Quick start (Docker)

```bash
docker compose up --build
# API      -> http://localhost:8000  (docs at /docs)
# Frontend -> http://localhost:5173
```

Reference data (accounts, symbols, positions) is seeded automatically on
startup.

## Run the backend locally

```bash
cd backend
pip install -r requirements.txt
# Uses in-memory fakes for Redis if it isn't reachable, so this runs standalone:
uvicorn app.main:app --reload
```

## Tests

```bash
cd backend
pytest            # 27 tests: per-rule units + engine + API integration (SQLite)
```

The test suite has **no external dependencies** — the API tests run against
in-memory SQLite and Redis is stubbed, so `pytest` works on a clean checkout.

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — components, data model, request flow
- [`docs/RULES_ENGINE.md`](docs/RULES_ENGINE.md) — engine design & how to add a rule
- [`docs/API.md`](docs/API.md) — routes, payloads, examples
- [`docs/SAMPLE_ALERTS.md`](docs/SAMPLE_ALERTS.md) — sample alerts for each rule
- [`docs/RESUME_BULLETS.md`](docs/RESUME_BULLETS.md) — resume bullets for a trading-desk role

> **Scope note:** This is an educational/portfolio project with simulated market
> data and simplified limits. It is not connected to a live venue and is not
> production risk software.
