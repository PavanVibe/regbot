from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import HTTPException, Request, Response
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import settings
from app.models import DailyUsage

VISITOR_COOKIE = "regbot_visitor"
ONE_YEAR_SECONDS = 365 * 24 * 60 * 60


def get_visitor_id(request: Request, response: Response) -> UUID:
    try:
        return UUID(request.cookies.get(VISITOR_COOKIE, ""))
    except ValueError:
        visitor_id = uuid4()
    response.set_cookie(
        VISITOR_COOKIE,
        str(visitor_id),
        max_age=ONE_YEAR_SECONDS,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
    )
    return visitor_id


def count_question(db: Session) -> None:
    query = insert(DailyUsage).values(day=datetime.now(UTC).date(), questions=1)
    query = query.on_conflict_do_update(
        index_elements=[DailyUsage.day],
        set_={"questions": DailyUsage.questions + 1},
        where=DailyUsage.questions < settings.daily_question_limit,
    ).returning(DailyUsage.questions)
    allowed = db.scalar(query)
    db.commit()
    if allowed is None:
        raise HTTPException(
            status_code=429,
            detail="RegBot has reached its question limit for today. Please try again tomorrow.",
        )
