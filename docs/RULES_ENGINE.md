# Rules Engine Design

## Goals

- **Composable** — each check is an independent unit; add/remove/reorder without
  touching others.
- **Pure & testable** — a rule is a function of its `RiskContext`; no I/O, so it
  can be unit-tested with a plain dataclass.
- **Explainable** — every rule returns a structured result with a human-readable
  message, so a block is never a black box to the desk.
- **Deterministic ordering** — cheapest/most-decisive checks first.

## Core types (`rules/base.py`)

```python
@dataclass
class RiskContext:
    order: OrderRequest
    account: AccountView
    symbol: SymbolView
    settings: Settings
    current_position: int      # signed shares held before this order
    is_duplicate: bool         # resolved via Redis before evaluation
    is_market_open: bool
    now_local: str
```

Convenience properties keep the rules terse and consistent:

- `ctx.effective_price` — limit price, or last trade for market orders
- `ctx.notional` — `effective_price * quantity`
- `ctx.limit(override, default)` — per-account override or global default

A rule implements one method:

```python
class Rule(Protocol):
    code: str
    phase: str  # "PRE_TRADE" | "POST_TRADE"
    def evaluate(self, ctx: RiskContext) -> RuleResult: ...
```

and returns one of three helpers:

| Helper | Severity | Meaning |
|---|---|---|
| `ok(code, msg)` | INFO | Passed |
| `warn(code, msg)` | WARN | Failed → **HOLD** for desk review |
| `block(code, msg)` | BLOCK | Failed → **REJECT** |

## Severity → decision mapping (`rules/engine.py`)

```
any BLOCK   -> REJECTED   (order never reaches the market)
any WARN    -> HELD       (queued for manual review / release)
otherwise   -> ACCEPTED
```

Pre-trade BLOCKs **short-circuit** post-trade evaluation: a rejected order has no
resulting position to check. This keeps the alert feed clean (you don't get a
position-limit alert on an order that was already rejected for buying power).

## Pipeline order (`rules/pretrade.py`)

Ordered cheapest/most-decisive first so an obviously-bad order is rejected early:

1. `RESTRICTED_SYMBOL` — hard compliance gate
2. `DUPLICATE_ORDER` — operational (Redis dedupe)
3. `MARKET_HOURS` — venue availability
4. `MAX_ORDER_SIZE` — shares + notional cap
5. `PRICE_COLLAR` — off-market limit protection
6. `BUYING_POWER` — funds check
7. `FAT_FINGER` — outlier heuristic (HOLD)

Then post-trade (`rules/posttrade.py`), only if no pre-trade BLOCK:

8. `POSITION_LIMIT` — resulting position (shares + notional) cap
9. `POSITION_FLIP` — unintended long↔short flip (HOLD)

## Limits: global defaults + per-account overrides

Global defaults live in `config.py` (env-overridable). Each account row may
override any limit; `ctx.limit(override, default)` resolves the effective value.
This mirrors how a desk runs firm-wide defaults with tighter limits on specific
accounts.

```python
max_shares = ctx.limit(ctx.account.max_order_shares,
                       ctx.settings.default_max_order_shares)
```

## Fat-finger heuristic

Two independent signals, either of which holds the order for review:

- **Notional ceiling** — order notional ≥ `default_fat_finger_notional`.
- **Quantity outlier** — quantity ≥ `qty_multiple ×` a *typical clip*, where the
  typical clip is estimated as `0.05% of the symbol's ADV`. A 5,000-share order
  in a name that typically trades in 50-share clips is flagged even if the
  notional is small.

## Price collar

Rejects limit orders whose price is more than `collar_pct` (default 5%) away from
the reference price (prior close, falling back to last trade). Market orders have
no limit to collar and are skipped. Guards against off-market limits that execute
at a bad print or rest stale.

## Adding a new rule

1. Write a class in `pretrade.py` / `posttrade.py` with `code`, `phase`, and
   `evaluate(ctx) -> RuleResult`.
2. Return `ok` / `warn` / `block` with a clear message and a `detail` dict.
3. Insert it into `PRE_TRADE_RULES` / `POST_TRADE_RULES` at the right priority.
4. Add a unit test using the `make_ctx` factory in `tests/conftest.py`.

No engine changes are required — the engine iterates the pipeline lists.

## Example: a rule

```python
class BuyingPowerRule:
    code = "BUYING_POWER"
    phase = "PRE_TRADE"

    def evaluate(self, ctx: RiskContext) -> RuleResult:
        if ctx.order.side != "BUY":
            return ok(self.code, "Sell order — buying power not consumed")
        if ctx.notional > ctx.account.buying_power:
            return block(self.code,
                f"Order notional ${ctx.notional:,.0f} exceeds buying power "
                f"${ctx.account.buying_power:,.0f}",
                {"notional": ctx.notional, "buying_power": ctx.account.buying_power})
        return ok(self.code, "Sufficient buying power")
```
