import re
from dataclasses import dataclass

from sqlalchemy import ColumnElement, Select, cast, func, select
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.orm import Session

from app.models import Chunk, Document
from app.services.embeddings import embed_query

TOP_K = 5
KEYWORD_WEIGHT = 0.5
THOUSANDS_SEPARATOR = re.compile(r"(?<=\d),(?=\d)")
ACRONYMS = {
    "CDD": "Customer Due Diligence",
    "CET1": "Common Equity Tier 1",
    "CRAR": "Capital to Risk-weighted Assets Ratio",
    "CRR": "Cash Reserve Ratio",
    "DLG": "Default Loss Guarantee",
    "HQLA": "High Quality Liquid Assets",
    "KYC": "Know Your Customer",
    "LCR": "Liquidity Coverage Ratio",
    "LSP": "Lending Service Provider",
    "NBFC": "Non-Banking Financial Company",
    "NPA": "Non-Performing Asset",
    "NSFR": "Net Stable Funding Ratio",
    "PCFC": "Pre-shipment Credit in Foreign Currency",
    "SLR": "Statutory Liquidity Ratio",
}
ACRONYM = re.compile(rf"\b({'|'.join(ACRONYMS)})s?\b", re.IGNORECASE)


@dataclass(frozen=True)
class SearchFilters:
    regulator: str | None = None
    year_from: int | None = None
    year_to: int | None = None


@dataclass(frozen=True)
class SearchResult:
    chunk: Chunk
    document: Document
    similarity: float
    score: float


def search(
    session: Session,
    question: str,
    filters: SearchFilters = SearchFilters(),
    limit: int = TOP_K,
    keyword_weight: float = KEYWORD_WEIGHT,
) -> list[SearchResult]:
    question = expand_acronyms(remove_thousands_separators(question))
    query = build_search_query(question, embed_query(question), filters, keyword_weight).limit(
        limit
    )
    return [SearchResult(*row) for row in session.execute(query)]


def build_search_query(
    question: str, embedding: list[float], filters: SearchFilters, keyword_weight: float
) -> Select:
    conditions = filter_conditions(filters)
    keyword = keyword_matches(question, conditions)
    keyword_coverage = func.coalesce(keyword.c.coverage, 0)
    similarity = 1 - Chunk.embedding.cosine_distance(embedding)
    score = (1 - keyword_weight) * similarity + keyword_weight * keyword_coverage
    return (
        select(Chunk, Document, similarity.label("similarity"), score.label("score"))
        .join(Document, Chunk.document_id == Document.id)
        .outerjoin(keyword, keyword.c.chunk_id == Chunk.id)
        .where(*conditions)
        .order_by(score.desc(), Chunk.id)
    )


def filter_conditions(filters: SearchFilters) -> list[ColumnElement[bool]]:
    conditions = []
    if filters.regulator:
        conditions.append(Document.regulator == filters.regulator)
    if filters.year_from is not None:
        conditions.append(Document.year >= filters.year_from)
    if filters.year_to is not None:
        conditions.append(Document.year <= filters.year_to)
    return conditions


def keyword_matches(question: str, conditions: list[ColumnElement[bool]]):
    terms = select(
        func.unnest(func.tsvector_to_array(func.to_tsvector("english", question))).label("term")
    ).cte("terms")
    matches = (
        select(terms.c.term, Chunk.id.label("chunk_id"))
        .join(Chunk, Chunk.search_vector.op("@@")(cast(func.quote_literal(terms.c.term), TSQUERY)))
        .join(Document, Chunk.document_id == Document.id)
        .where(*conditions)
        .cte("matches")
    )
    chunk_count = select(func.count(Chunk.id)).scalar_subquery()
    rarity = (
        select(
            terms.c.term,
            func.ln(1.0 * chunk_count / func.greatest(func.count(matches.c.chunk_id), 1)).label(
                "weight"
            ),
        )
        .outerjoin(matches, matches.c.term == terms.c.term)
        .group_by(terms.c.term)
        .cte("rarity")
    )
    total_weight = select(func.nullif(func.sum(rarity.c.weight), 0)).scalar_subquery()
    return (
        select(matches.c.chunk_id, (func.sum(rarity.c.weight) / total_weight).label("coverage"))
        .join(rarity, rarity.c.term == matches.c.term)
        .group_by(matches.c.chunk_id)
        .cte("keyword_matches")
    )


def remove_thousands_separators(text: str) -> str:
    return THOUSANDS_SEPARATOR.sub("", text)


def expand_acronyms(text: str) -> str:
    def expand(match: re.Match) -> str:
        full_name = ACRONYMS[match.group(1).upper()]
        is_spelled_out = full_name.casefold() in text.casefold()
        return match.group(0) if is_spelled_out else f"{match.group(0)} ({full_name})"

    return ACRONYM.sub(expand, text)
