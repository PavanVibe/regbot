from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ChatMessage
from app.schemas import HistoryItem

router = APIRouter(tags=["chat"])


@router.get("/history", response_model=list[HistoryItem])
def list_history(limit: Annotated[int, Query(ge=1, le=200)] = 50, db: Session = Depends(get_db)):
    newest = db.scalars(select(ChatMessage).order_by(ChatMessage.id.desc()).limit(limit)).all()
    return newest[::-1]
