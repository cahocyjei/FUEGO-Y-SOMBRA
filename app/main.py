from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import router as api_v1_router
from app.core.config import API_TITLE, API_V1_PREFIX, API_VERSION
from app.db.init import initialize_database


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    initialize_database()
    yield


app = FastAPI(title=API_TITLE, version=API_VERSION, lifespan=lifespan)
app.include_router(api_v1_router, prefix=API_V1_PREFIX)


@app.get("/health", tags=["Estado"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
