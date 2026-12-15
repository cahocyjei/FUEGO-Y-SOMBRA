from fastapi import FastAPI

from app.api.v1.router import router as api_v1_router
from app.core.config import API_TITLE, API_V1_PREFIX, API_VERSION


app = FastAPI(title=API_TITLE, version=API_VERSION)
app.include_router(api_v1_router, prefix=API_V1_PREFIX)


@app.get("/health", tags=["Estado"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
