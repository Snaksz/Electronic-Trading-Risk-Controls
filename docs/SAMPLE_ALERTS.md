# Sample Alerts

One representative alert per rule, in the shape returned by `GET /api/alerts`.
`severity` drives the decision: **BLOCK → REJECTED**, **WARN → HELD**.

## Pre-trade

### MAX_ORDER_SIZE (BLOCK)
```json
{"rule_code": "MAX_ORDER_SIZE", "severity": "BLOCK", "phase": "PRE_TRADE",
 "account_id": "RET-1002", "symbol": "AAPL",
 "message": "Order qty 50,000 exceeds max 2,000 shares"}
```

### RESTRICTED_SYMBOL (BLOCK)
```json
{"rule_code": "RESTRICTED_SYMBOL", "severity": "BLOCK", "phase": "PRE_TRADE",
 "account_id": "RET-1001", "symbol": "GME",
 "message": "GME is restricted: volatility halt / surveillance"}
```

### PRICE_COLLAR (BLOCK)
```json
{"rule_code": "PRICE_COLLAR", "severity": "BLOCK", "phase": "PRE_TRADE",
 "account_id": "RET-1001", "symbol": "AAPL",
 "message": "Limit $250.00 is +19.0% vs ref $210.00 (collar ±5%)"}
```

### DUPLICATE_ORDER (BLOCK)
```json
{"rule_code": "DUPLICATE_ORDER", "severity": "BLOCK", "phase": "PRE_TRADE",
 "account_id": "RET-1001", "symbol": "MSFT",
 "message": "Duplicate of a recent identical order (within 30s)"}
```

### FAT_FINGER — large notional (WARN → HOLD)
```json
{"rule_code": "FAT_FINGER", "severity": "WARN", "phase": "PRE_TRADE",
 "account_id": "PRO-2001", "symbol": "AAPL",
 "message": "Large notional $125,000 (≥ $100,000) — confirm before send"}
```

### FAT_FINGER — quantity outlier (WARN → HOLD)
```json
{"rule_code": "FAT_FINGER", "severity": "WARN", "phase": "PRE_TRADE",
 "account_id": "RET-1001", "symbol": "XYZ",
 "message": "Qty 5,000 is 33x a typical clip for XYZ — possible fat-finger"}
```

### MARKET_HOURS — market order (BLOCK)
```json
{"rule_code": "MARKET_HOURS", "severity": "BLOCK", "phase": "PRE_TRADE",
 "account_id": "RET-1001", "symbol": "SPY",
 "message": "Market order outside RTH (09:30-16:00 America/New_York); now 18:42"}
```

### MARKET_HOURS — limit order (WARN → HOLD)
```json
{"rule_code": "MARKET_HOURS", "severity": "WARN", "phase": "PRE_TRADE",
 "account_id": "RET-1001", "symbol": "SPY",
 "message": "Order received outside RTH; will queue for the open (now 18:42)"}
```

### BUYING_POWER (BLOCK)
```json
{"rule_code": "BUYING_POWER", "severity": "BLOCK", "phase": "PRE_TRADE",
 "account_id": "RET-1002", "symbol": "AAPL",
 "message": "Order notional $212,500 exceeds buying power $5,000"}
```

## Post-trade

### POSITION_LIMIT (BLOCK)
```json
{"rule_code": "POSITION_LIMIT", "severity": "BLOCK", "phase": "POST_TRADE",
 "account_id": "RET-1001", "symbol": "AAPL",
 "message": "Resulting position 5,500 exceeds max 5,000 shares in AAPL"}
```

### POSITION_FLIP (WARN → HOLD)
```json
{"rule_code": "POSITION_FLIP", "severity": "WARN", "phase": "POST_TRADE",
 "account_id": "PRO-2001", "symbol": "TSLA",
 "message": "Order flips TSLA from short -4,000 to long 1,000"}
```

## Example: one order, multiple blocks

Submitting a 50,000-share **market** order in restricted symbol **XYZ** on the
small account **RET-1002**, outside market hours, produces four alerts and a
single `REJECTED` decision:

```
BLOCK  RESTRICTED_SYMBOL  XYZ is restricted: restricted list — low float
BLOCK  MARKET_HOURS       Market order outside RTH (09:30-16:00 ...); now 18:42
BLOCK  MAX_ORDER_SIZE     Order qty 50,000 exceeds max 2,000 shares
BLOCK  BUYING_POWER       Order notional $52,500 exceeds buying power $5,000
```

The engine reports **all** violations (not just the first) so the desk sees the
full risk picture, while `blocked_by` lists every rule that forced the reject.
