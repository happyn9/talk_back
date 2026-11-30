from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import get_settings
from app.db import engine
from app.routers import admin, public

settings = get_settings()
app = FastAPI(title="Talk The Talk API (backend temporaire)", version="0.1.0",
              docs_url="/docs" if settings.environment != "production" else None, redoc_url=None)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_origin_list, allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type", "X-Admin-Key"],
)
app.include_router(public.router)
app.include_router(admin.router)


@app.get("/health", tags=["ops"])
def health() -> dict:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}
