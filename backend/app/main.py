import os
import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.auth import router as auth_router
from app.api.price_alerts import router as price_alerts_router
from app.api.price_checks import router as price_checks_router
from app.api.product_watches import router as product_watches_router
from app.db.base import Base
from app.db.session import engine
from app.services.avatar_storage import AVATAR_DIRECTORY, AVATAR_URL_PREFIX
from app.tasks.run_price_checks import run_price_checks_once


async def run_recurring_price_checks(interval_seconds: int) -> None:
    while True:
        await asyncio.to_thread(run_price_checks_once)
        await asyncio.sleep(interval_seconds)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    Base.metadata.create_all(bind=engine)
    interval_seconds = int(os.getenv("PRICE_CHECK_INTERVAL_SECONDS", "7200"))
    scheduler_task = asyncio.create_task(
        run_recurring_price_checks(max(interval_seconds, 60))
    )
    try:
        yield
    finally:
        scheduler_task.cancel()
        await asyncio.gather(scheduler_task, return_exceptions=True)


app = FastAPI(
    title="Price Alerts API",
    version="1.0.0",
    lifespan=lifespan,
)

frontend_origins = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_methods=["DELETE", "GET", "PATCH", "POST", "PUT"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(price_alerts_router, prefix="/api/v1")
app.include_router(product_watches_router, prefix="/api/v1")
app.include_router(price_checks_router, prefix="/api/v1")
app.mount(
    AVATAR_URL_PREFIX,
    StaticFiles(directory=AVATAR_DIRECTORY, check_dir=False),
    name="avatars",
)


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Price Alerts API is running"}
