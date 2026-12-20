from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_visitor_id
from app.models import ChatMessage
from app.schemas import HistoryItem

router = APIRouter(tags=["chat"])


@router.get("/history", response_model=list[HistoryItem])
def list_history(
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    visitor_id: UUID = Depends(get_visitor_id),
    db: Session = Depends(get_db),
):
    newest = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.visitor_id == visitor_id)
        .order_by(ChatMessage.id.desc())
        .limit(limit)
    ).all()
    return newest[::-1]
