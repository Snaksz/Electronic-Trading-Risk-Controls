"""FastAPI application entrypoint for the Trading Risk Controls service."""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .redis_client import redis_client
from .routers import alerts, orders, risk

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("risk")

app = FastAPI(
    title="Electronic Trading Risk Controls",
    description="Pre-trade and post-trade risk checks for retail equity orders.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # demo only; restrict in production
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(risk.router)
app.include_router(orders.router)
app.include_router(alerts.router)


@app.on_event("startup")
def _startup() -> None:
    # Seed reference data lazily so the app runs even without a migration step.
    try:
        from .seed import seed
        seed()
        log.info("Reference data seeded.")
    except Exception as exc:  # noqa: BLE001
        log.warning("Seed skipped: %s", exc)


@app.get("/health")
def health() -> dict:
    try:
        redis_ok = bool(redis_client.ping())
    except Exception:  # noqa: BLE001
        redis_ok = False
    return {"status": "ok", "redis": redis_ok}
