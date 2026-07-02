# Resume Bullets — Electronic Trading Risk Controls

Pick 3–5 that match the job description. Swap the bracketed metrics for your own
once you extend the project (e.g. add benchmarks or a bigger rule set).

## Project-summary line (top of a project entry)

> **Electronic Trading Risk Controls** — Designed and built a pre-trade /
> post-trade risk gateway for retail equity order flow (Python, FastAPI,
> PostgreSQL, Redis, React, Docker) implementing nine configurable risk checks
> with an ACCEPT / HOLD / REJECT decision engine and a surveillance alert feed.

## Impact / ownership bullets

- Built a **pre-trade and post-trade risk engine** enforcing max order size,
  restricted-symbol, price-collar, buying-power, and position-limit checks,
  producing an explainable ACCEPT/HOLD/REJECT decision on every order.
- Engineered **operational-risk controls** — fat-finger detection (notional and
  quantity-vs-ADV outliers) and **duplicate-order suppression using Redis atomic
  `SET NX EX`** — to catch erroneous flow before it reached the market.
- Implemented **market-hours validation** against an exchange calendar/timezone,
  blocking market orders and holding limit orders received outside regular
  trading hours.
- Modeled **firm-wide default limits with per-account overrides** (order and
  position caps in both shares and notional), mirroring how a desk tightens risk
  on specific accounts.
- Designed a **composable, pure-function rules engine** where each check is an
  independently unit-tested unit, enabling new limits to be added with no changes
  to the evaluation core.
- Persisted every decision and violation as a **surveillance alert feed** and a
  full order audit trail in PostgreSQL, giving the desk real-time visibility into
  each block and its reason.
- Delivered a **React desk console** for order entry, live per-rule risk
  decisions, and alert monitoring, backed by a documented FastAPI service.
- Shipped the full stack with **Docker Compose** and a **27-test suite**
  (per-rule units + API integration) that runs with zero external dependencies.

## Skills / keyword line

> Pre-trade & post-trade risk controls · order risk checks (size, price collar,
> buying power, position limits) · fat-finger & duplicate-order detection ·
> restricted lists · market-hours validation · rules-engine design · Python ·
> FastAPI · PostgreSQL · Redis · React · Docker · automated testing

## Talking points for interviews

- **Why resolve context up front?** Rules stay pure and I/O-free, so they're fast
  on the order path and testable without a DB — I can unit-test a position-limit
  breach with a plain dataclass.
- **Why short-circuit post-trade on a pre-trade block?** A rejected order has no
  resulting position; skipping keeps the alert feed signal-rich (no
  position-limit noise on an order already killed for buying power).
- **Why Redis for duplicates?** `SET NX EX` makes the check-and-set atomic across
  API workers, so two identical orders racing through different processes can't
  both pass — a real concern for a horizontally scaled gateway.
- **BLOCK vs WARN.** Hard limits reject; heuristics (fat-finger, position flip)
  hold for desk review instead of silently killing a legitimate large order.
- **Extending it:** intraday running-limit counters in Redis, a real exchange
  calendar and market-data feed, per-desk rule config, and a Kafka decision log
  for surveillance replay.
