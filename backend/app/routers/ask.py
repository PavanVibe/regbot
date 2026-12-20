import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import count_question, get_visitor_id
from app.models import ChatMessage
from app.schemas import AskRequest, AskResponse
from app.services.llm import LLMError, LLMUnavailableError
from app.services.rag import answer_question
from app.services.retriever import SearchFilters

logger = logging.getLogger(__name__)
router = APIRouter(tags=["chat"])


@router.post("/ask", response_model=AskResponse)
def ask(
    request: AskRequest,
    visitor_id: UUID = Depends(get_visitor_id),
    db: Session = Depends(get_db),
) -> AskResponse:
    count_question(db)
    filters = request.filters.model_dump(exclude_none=True) if request.filters else {}
    try:
        result = answer_question(db, request.question, SearchFilters(**filters))
    except LLMUnavailableError as error:
        logger.warning("LLM unavailable: %s", error)
        raise HTTPException(status_code=503, detail=str(error)) from error
    except LLMError as error:
        logger.exception("LLM request failed")
        raise HTTPException(status_code=502, detail=str(error)) from error

    response = AskResponse(
        answer=result.answer, citations=result.citations, confidence=result.confidence
    )
    db.add(
        ChatMessage(
            visitor_id=visitor_id,
            question=request.question,
            filters=filters or None,
            **response.model_dump(mode="json"),
        )
    )
    db.commit()
    return response
