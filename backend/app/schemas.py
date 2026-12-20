from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Regulator = Literal["RBI", "BIS"]
Confidence = Literal["high", "medium", "low", "none"]
Year = Annotated[int, Field(ge=1900, le=2100)]
Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=1000)]


class AskFilters(BaseModel):
    regulator: Regulator | None = None
    year_from: Year | None = None
    year_to: Year | None = None

    @model_validator(mode="after")
    def check_year_range(self) -> Self:
        if self.year_from and self.year_to and self.year_from > self.year_to:
            raise ValueError("year_from must not be after year_to")
        return self


class AskRequest(BaseModel):
    question: Question
    filters: AskFilters | None = None


class Citation(BaseModel):
    number: int
    doc_title: str
    regulator: Regulator
    year: int
    section: str | None
    page: int
    page_end: int
    snippet: str


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    confidence: Confidence


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    regulator: Regulator
    year: int
    filename: str
    page_count: int
    chunk_count: int
    ingested_at: datetime


class HistoryItem(AskResponse):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question: str
    filters: AskFilters | None
    created_at: datetime
