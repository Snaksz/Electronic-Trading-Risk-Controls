# Architecture

## Overview

The system sits **between the order-entry client and the market**, acting as a
risk gateway. Every order is evaluated by the rules engine before it can be
released; the engine's verdict and any triggered alerts are persisted for the
desk and surveillance.

```
                      ┌─────────────────────────────────────────────┐
                      │                 FastAPI service              │
  React UI            │                                             │
  (order ticket,      │   POST /api/orders / /api/risk/check         │
   alert feed) ──────▶│        │                                    │
                      │        ▼                                    │
                      │   ┌──────────────┐   resolve context        │
                      │   │  Risk router │──────────────┐           │
                      │   └──────┬───────┘              │           │
                      │          ▼                      ▼           │
                      │   ┌──────────────┐        ┌───────────┐     │
                      │   │ Rules engine │        │ Redis     │     │
                      │   │  pre + post  │◀───────│ dedupe    │     │
                      │   └──────┬───────┘        └───────────┘     │
                      │          ▼                                  │
                      │   decision + alerts                         │
                      └──────────┬──────────────────────────────────┘
                                 ▼
                        ┌──────────────────┐
                        │   PostgreSQL     │  accounts, symbols,
                        │                  │  positions, orders, alerts
                        └──────────────────┘
```

## Components

### FastAPI service (`backend/app`)
- **`routers/`** — HTTP surface. `risk.py` builds a `RiskContext` and calls the
  engine; `orders.py` and `alerts.py` are read endpoints for the UI.
- **`rules/`** — the engine. Pure evaluation, no I/O (see `RULES_ENGINE.md`).
- **`services/`** — side-effecting helpers: `market_data.py` (exchange calendar),
  `alerts.py` (persist alerts).
- **`redis_client.py`** — duplicate detection via atomic `SET NX EX`, with an
  in-process fake so the app and tests run without Redis.

### PostgreSQL
System of record for reference and audit data. Tables:

| Table | Purpose |
|---|---|
| `accounts` | Buying power + per-account risk overrides (order/position caps, restricted flag) |
| `symbols` | Last/reference price, ADV, restricted flag + reason |
| `positions` | Signed share holdings per account/symbol (drives post-trade checks) |
| `orders` | Every submitted order with status and reject reason (audit trail) |
| `alerts` | One row per non-passing rule result (surveillance feed) |

### Redis
Low-latency, cross-worker state. Used here for **duplicate-order fingerprints**
with a TTL window. In a fuller build it would also hold intraday running
notional/position counters so limits are enforced without a DB round-trip on the
hot path.

### React frontend
A desk-style single screen: an **order ticket** (dry-run check or submit), a
**risk decision** table showing every rule's verdict, and a **live alert feed**.

## Request flow (submit order)

1. Client `POST /api/orders`.
2. Router loads the account, symbol, and current position from Postgres.
3. Router resolves environmental context: market open/closed (exchange calendar)
   and duplicate status (Redis `SET NX EX` on the order fingerprint).
4. All data is packed into an immutable `RiskContext` — **no rule performs I/O**.
5. Engine runs pre-trade rules (short-circuits post-trade on any BLOCK), then
   post-trade rules on the projected position.
6. Engine returns a `RiskDecision` (ACCEPTED / HELD / REJECTED + per-rule detail).
7. Router persists the order with its status and writes an alert per failing
   rule. The decision is returned to the client.

## Why context is resolved up front

Resolving all account/symbol/market/dedupe data **before** evaluation keeps each
rule a pure function of its inputs. That makes rules trivially unit-testable
(no DB or Redis in tests), deterministic, and fast — the evaluation loop touches
no external systems, which matters for a component on the order path.

## Scaling / production considerations (out of scope here)

- Enforce intraday running limits in Redis (atomic counters) rather than
  recomputing from Postgres per order.
- Replace the simplified market calendar with a real exchange calendar
  (holidays, half-days) and a live market-data feed for reference prices.
- Add authn/authz, request signing, and per-desk rule configuration.
- Emit decisions to a durable event log (Kafka) for surveillance and replay.
- Horizontal scale behind a load balancer; the engine is stateless.
