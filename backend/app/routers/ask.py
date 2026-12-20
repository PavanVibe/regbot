import logging
from dataclasses import asdict
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import count_question, get_visitor_id
from app.models import ChatMessage
from app.schemas import AskRequest, AskResponse
from app.services.llm import LLMError, LLMUnavailableError
from app.services.rag import answer_question
from app.services.retriever import SearchFilters
from app.services.validator import Turn

logger = logging.getLogger(__name__)
router = APIRouter(tags=["chat"])

MAX_TURNS = 3


@router.post("/ask", response_model=AskResponse)
def ask(
    request: AskRequest,
    visitor_id: UUID = Depends(get_visitor_id),
    db: Session = Depends(get_db),
) -> AskResponse:
    count_question(db)
    filters = request.filters.model_dump(exclude_none=True) if request.filters else {}
    turns = load_recent_turns(db, visitor_id, request.chat_id)
    try:
        result = answer_question(db, request.question, SearchFilters(**filters), turns)
    except LLMUnavailableError as error:
        logger.warning("LLM unavailable: %s", error)
        raise HTTPException(status_code=503, detail=str(error)) from error
    except LLMError as error:
        logger.exception("LLM request failed")
        raise HTTPException(status_code=502, detail=str(error)) from error

    response = AskResponse(chat_id=request.chat_id, **asdict(result))
    db.add(
        ChatMessage(
            visitor_id=visitor_id,
            chat_id=request.chat_id,
            question=request.question,
            filters=filters or None,
            **response.model_dump(mode="json", exclude={"chat_id"}),
        )
    )
    db.commit()
    return response


def load_recent_turns(db: Session, visitor_id: UUID, chat_id: UUID) -> list[Turn]:
    question = func.coalesce(ChatMessage.searched_question, ChatMessage.question)
    newest = db.execute(
        select(question, ChatMessage.answer)
        .where(ChatMessage.visitor_id == visitor_id, ChatMessage.chat_id == chat_id)
        .order_by(ChatMessage.id.desc())
        .limit(MAX_TURNS)
    )
    return [Turn(*row) for row in newest][::-1]
