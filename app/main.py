from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from . import models  # noqa: F401  (enregistre les tables sur Base.metadata)
from .config import settings
from .database import Base, engine
from .routers import leads


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Crée quote_requests et contact_messages si elles n'existent pas (ne modifie pas les tables existantes).
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


app = FastAPI(title="HYBRVOLT API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)

app.include_router(leads.router)


@app.get("/api/health", tags=["health"])
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Base de données injoignable.")
    return {"status": "ok", "database": settings.db_name}
