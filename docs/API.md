# API Reference

Base URL (local): `http://localhost:8000`
Interactive docs: `http://localhost:8000/docs` (Swagger UI, auto-generated).

## `POST /api/risk/check` — dry-run risk check

Runs the full rules engine **without persisting** an order and **without
consuming** the duplicate-detection window. Use it to pre-validate an order
ticket.

Request:

```json
{
  "account_id": "RET-1001",
  "symbol": "AAPL",
  "side": "BUY",
  "quantity": 100,
  "order_type": "LIMIT",
  "limit_price": 211.00,
  "client_order_id": "optional-idempotency-key"
}
```

Response `200`:

```json
{
  "order_id": "chk_0a1b2c3d4e",
  "decision": "ACCEPTED",
  "phase": "POST_TRADE",
  "blocked_by": [],
  "results": [
    {"rule_code": "RESTRICTED_SYMBOL", "passed": true,  "severity": "INFO",
     "message": "Symbol/account tradable", "detail": {}},
    {"rule_code": "PRICE_COLLAR",      "passed": true,  "severity": "INFO",
     "message": "Limit within price collar", "detail": {}},
    {"rule_code": "POSITION_LIMIT",    "passed": true,  "severity": "INFO",
     "message": "Within position limits", "detail": {}}
  ]
}
```

## `POST /api/orders` — submit an order

Runs the engine, **persists** the order with its status (`ACCEPTED` / `HELD` /
`REJECTED`), consumes the duplicate window, and writes an alert per failing rule.

Request: same schema as `/api/risk/check`.

Response `201`: same `RiskDecision` schema as above.

Example (rejected):

```json
{
  "order_id": "ord_7f9e1a2b3c",
  "decision": "REJECTED",
  "phase": "PRE_TRADE",
  "blocked_by": ["MAX_ORDER_SIZE", "BUYING_POWER"],
  "results": [
    {"rule_code": "MAX_ORDER_SIZE", "passed": false, "severity": "BLOCK",
     "message": "Order qty 50,000 exceeds max 10,000 shares",
     "detail": {"quantity": 50000, "max_shares": 10000}},
    {"rule_code": "BUYING_POWER", "passed": false, "severity": "BLOCK",
     "message": "Order notional $10,550,000 exceeds buying power $50,000",
     "detail": {"notional": 10550000, "buying_power": 50000}}
  ]
}
```

## `GET /api/alerts` — surveillance feed

Query params: `severity` (`INFO|WARN|BLOCK`), `account_id`, `limit` (≤ 500).

```json
[
  {"id": 12, "order_id": "ord_7f9e1a2b3c", "account_id": "RET-1002",
   "symbol": "XYZ", "rule_code": "RESTRICTED_SYMBOL", "severity": "BLOCK",
   "phase": "PRE_TRADE", "message": "XYZ is restricted: restricted list — low float",
   "created_at": "2026-07-01T14:32:11Z"}
]
```

## Reference-data endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/accounts` | Accounts with buying power and limit overrides |
| `GET` | `/api/symbols` | Symbols with prices, ADV, restricted flag |
| `GET` | `/api/orders?limit=100` | Recent orders with status + reject reason |
| `GET` | `/health` | Liveness + Redis connectivity |

## Decision semantics

| `decision` | Meaning | Persisted order status |
|---|---|---|
| `ACCEPTED` | Passed all checks; releasable to market | `ACCEPTED` |
| `HELD` | ≥1 WARN, no BLOCK; needs desk review | `HELD` |
| `REJECTED` | ≥1 BLOCK; never sent | `REJECTED` |

## curl quick test

```bash
curl -s localhost:8000/api/risk/check -H 'content-type: application/json' -d '{
  "account_id":"RET-1002","symbol":"GME","side":"BUY",
  "quantity":100,"order_type":"LIMIT","limit_price":24.0}' | jq
```
