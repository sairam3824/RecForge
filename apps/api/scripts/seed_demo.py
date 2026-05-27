from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apps.api.app.db.base import Base
from apps.api.app.db.session import SessionLocal, engine
from apps.api.app.services.seed_service import seed_demo_data


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        payload = seed_demo_data(db)
    print(payload)


if __name__ == "__main__":
    main()
