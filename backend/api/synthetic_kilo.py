"""Opt-in, admin-only synthetic connectivity probe; never handles patient data."""
from __future__ import annotations

import asyncio
import os
import time
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import Column, DateTime, MetaData, String
from sqlalchemy.orm import declarative_base
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_current_user
from core.config import settings
from core.database import Base, engine, get_db
from models.medical import User
from services.local_llm import LocalLLMClient, LocalLLMUnavailable

router = APIRouter()
_PROVIDER = "kilo"
_MODEL = "baidu/ernie-5.5-flash-preview:free"
_URL = "https://ai-gateway.kilo.ai/api/v1/chat/completions"
_PROMPT = "What is 2 plus 2? Reply only with one number."


ProbeBase = declarative_base(metadata=MetaData(schema=Base.metadata.schema))


class SyntheticProbeQuota(ProbeBase):
    __tablename__ = "synthetic_probe_quota"
    scope = Column(String(80), primary_key=True)
    last_run_at = Column(DateTime, nullable=False)


def _enabled() -> bool:
    # This route must never be enabled on a production deployment, even by an
    # accidentally inherited flag. Preview has to use a dedicated database.
    if settings.is_production or os.getenv("VERCEL_ENV", "").lower() == "production":
        return False
    if os.getenv("VERCEL") and os.getenv("VERCEL_ENV", "").lower() != "preview":
        return False
    return (os.getenv("SYNTHETIC_KILO_ENABLED") == "1" and
            os.getenv("SYNTHETIC_KILO_ISOLATED_DB") == "1")


async def init_synthetic_probe_storage() -> None:
    """Create quota table only after an operator opts into an isolated copy."""
    if not _enabled() or (os.getenv("VERCEL") and engine.dialect.name != "postgresql"):
        return
    async with engine.begin() as conn:
        await conn.run_sync(ProbeBase.metadata.create_all)


async def _reserve_quota(db: AsyncSession, user_id: int) -> bool:
    """Atomically reserve per-admin/hour and global/minute across instances."""
    dialect = db.get_bind().dialect.name
    # SQLite is suitable for local tests, but never for Vercel: its ephemeral
    # per-instance filesystem cannot provide a shared quota.
    if dialect not in ("postgresql", "sqlite") or (os.getenv("VERCEL") and dialect != "postgresql"):
        raise RuntimeError("Shared quota storage is unavailable")
    insert = pg_insert if dialect == "postgresql" else sqlite_insert
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    for scope, interval in (("global", 60), (f"user:{user_id}", 3600)):
        stmt = insert(SyntheticProbeQuota).values(scope=scope, last_run_at=now)
        stmt = stmt.on_conflict_do_update(
            index_elements=[SyntheticProbeQuota.scope],
            set_={"last_run_at": now},
            where=SyntheticProbeQuota.last_run_at <= now - timedelta(seconds=interval),
        ).returning(SyntheticProbeQuota.scope)
        result = await db.execute(stmt)
        if result.scalar_one_or_none() is None:
            await db.rollback()
            return False
    await db.commit()
    return True


@router.post("/research/synthetic-kilo")
async def synthetic_kilo_probe(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not _enabled():
        raise HTTPException(status_code=404, detail="Not found")
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    if await request.body():
        raise HTTPException(status_code=400, detail="This fixed-input probe accepts no request body")
    try:
        permitted = await _reserve_quota(db, current_user.id)
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=503, detail="Probe quota storage unavailable") from None
    if not permitted:
        raise HTTPException(status_code=429, detail="Synthetic probe limit reached")

    started = time.monotonic()
    result = "unavailable"
    try:
        client = LocalLLMClient(endpoint=_URL, model=_MODEL, timeout=30)
        content = await asyncio.to_thread(client.complete, [{"role": "user", "content": _PROMPT}], max_tokens=350)
        if content.strip() == "4":
            result = "ok"
    except LocalLLMUnavailable:
        pass
    latency_ms = round((time.monotonic() - started) * 1000)
    return JSONResponse(status_code=200 if result == "ok" else 503, content={
        "provider": _PROVIDER, "status": result, "latency_ms": latency_ms,
    }, headers={"Cache-Control": "no-store"})
