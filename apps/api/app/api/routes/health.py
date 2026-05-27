from fastapi import APIRouter
from sqlalchemy import text

from apps.api.app.db.session import SessionLocal
from apps.api.app.services.cache_service import get_redis_client

router = APIRouter()


@router.get("/health")
def health() -> dict:
    redis_ok = False
    client = get_redis_client()
    if client:
        try:
            redis_ok = client.ping()
        except Exception:
            redis_ok = False

    db_ok = False
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        db_ok = False

    overall = "ok" if (redis_ok and db_ok) else "degraded"
    return {"status": overall, "redis": redis_ok, "database": db_ok}

