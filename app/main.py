from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.api.v1.router import router as api_v1_router
from app.core.config import API_TITLE, API_V1_PREFIX, API_VERSION
from app.db.init import initialize_database
from app.services.errors import ServiceError


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    initialize_database()
    yield


app = FastAPI(title=API_TITLE, version=API_VERSION, lifespan=lifespan)
app.include_router(api_v1_router, prefix=API_V1_PREFIX)


@app.exception_handler(ServiceError)
async def handle_service_error(_, error: ServiceError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status_code,
        content={"detail": str(error)},
    )


@app.get("/health", tags=["Estado"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
