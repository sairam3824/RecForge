from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from apps.api.app.db.session import get_db
from apps.api.app.schemas import ItemListResponse, ItemResponse
from apps.api.app.services.item_service import get_item, list_items, serialize_item

router = APIRouter()


@router.get("", response_model=ItemListResponse)
def items(
    q: str | None = Query(default=None),
    genre: str | None = Query(default=None),
    limit: int = Query(default=24, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> ItemListResponse:
    rows, total = list_items(db, query=q, genre=genre, limit=limit, offset=offset)
    return ItemListResponse(items=[serialize_item(item) for item in rows], total=total)


@router.get("/{item_id}", response_model=ItemResponse)
def item_detail(item_id: int, db: Session = Depends(get_db)) -> ItemResponse:
    item = get_item(db, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return ItemResponse.model_validate(serialize_item(item))

