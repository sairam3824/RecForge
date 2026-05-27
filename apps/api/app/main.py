from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.app.api.router import api_router
from apps.api.app.core.config import settings
from apps.api.app.core.logging import configure_logging
from apps.api.app.db.base import Base
from apps.api.app.db.session import SessionLocal, engine
from apps.api.app.services.experiment_service import ensure_default_experiment


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        ensure_default_experiment(db)
    yield


app = FastAPI(title=settings.project_name, version="0.1.0", lifespan=lifespan)

if settings.app_env == "production":
    _allowed_origins = [settings.next_public_api_url.rsplit(":", 1)[0] + f":{settings.web_port}"]
else:
    _allowed_origins = [
        f"http://localhost:{settings.web_port}",
        f"http://127.0.0.1:{settings.web_port}",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

