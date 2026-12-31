from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.rbac import router as rbac_router
from app.api.v1.auth import router as auth_router
from app.api.v1.user import router as user_router
from app.api.v1.applications import router as applications_router
from app.api.v1.roles import router as roles_router
from app.api.v1.permissions import router as permissions_router
from app.api.v1.audit import router as audit_router
from app.api.pages import router as pages_router
from app.core.scheduler import (
    start_health_check_scheduler,
    stop_health_check_scheduler,
)
from app.db.session import get_db
import uuid

from fastapi import Request
from app.api.v1.sessions import router as sessions_router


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

app.include_router(rbac_router)
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(applications_router)
app.include_router(roles_router)
app.include_router(permissions_router)
app.include_router(audit_router)
app.include_router(pages_router)
app.include_router(sessions_router)


@app.middleware("http")
async def request_id_middleware(
    request: Request,
    call_next,
):

    request_id = str(uuid.uuid4())

    request.state.request_id = request_id

    response = await call_next(request)

    response.headers["X-Request-ID"] = request_id

    return response


@app.get("/")
async def root():
    return {
        "service": "Enterprise IAM Service",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    return {"status": "UP", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.get("/health/db")
async def database_health(db: AsyncSession = Depends(get_db)):
    await db.execute(text("SELECT 1"))

    return {"database": "PostgreSQL", "status": "CONNECTED"}
