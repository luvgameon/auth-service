from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import router as auth_router
from app.api.v1.user import router as user_router
from app.core.scheduler import (
    start_health_check_scheduler,
    stop_health_check_scheduler,
)
from app.db.session import get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler_task = start_health_check_scheduler()
    try:
        yield
    finally:
        await stop_health_check_scheduler(scheduler_task)


app = FastAPI(
    title="Enterprise IAM Service",
    description="Centralized Identity and Access Management API",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(user_router)


@app.get("/")
async def root():
    return {
        "service": "Enterprise IAM Service",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "UP",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }
    
@app.get("/health/db")
async def database_health(
    db: AsyncSession = Depends(get_db)
):
    await db.execute(text("SELECT 1"))

    return {
        "database": "PostgreSQL",
        "status": "CONNECTED"
    }