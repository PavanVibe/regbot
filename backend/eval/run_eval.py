import json
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Chunk, Document
from app.services.retriever import KEYWORD_WEIGHT, TOP_K, SearchResult, search

EVAL_DIR = Path(__file__).parent
EVAL_SET = EVAL_DIR / "eval_set.json"
REPORT = EVAL_DIR / "report.md"
METHODS = {"Semantic only": 0.0, "Hybrid": KEYWORD_WEIGHT}


@dataclass(frozen=True)
class Outcome:
    item: dict
    document_rank: int | None
    clause_rank: int | None
    top_source: str


def evaluate_item(session: Session, item: dict, keyword_weight: float) -> Outcome:
    results = search(session, item["question"], keyword_weight=keyword_weight)
    return Outcome(
        item=item,
        document_rank=first_rank(results, lambda result: is_expected_document(result, item)),
        clause_rank=first_rank(results, lambda result: is_expected_clause(result, item)),
        top_source=f"{results[0].document.title}, p. {results[0].chunk.page_start}",
    )


def first_rank(results: list[SearchResult], is_match) -> int | None:
    return next((rank for rank, result in enumerate(results, 1) if is_match(result)), None)


def is_expected_document(result: SearchResult, item: dict) -> bool:
    return result.document.filename == item["expected_document"]


def is_expected_clause(result: SearchResult, item: dict) -> bool:
    return is_expected_document(result, item) and normalize(item["evidence"]) in normalize(
        result.chunk.content
    )


def normalize(text: str) -> str:
    return " ".join(text.split())


def count_hits(ranks: list[int | None], limit: int = TOP_K) -> int:
    return sum(rank is not None and rank <= limit for rank in ranks)


def mean_reciprocal_rank(ranks: list[int | None]) -> float:
    return sum(1 / rank for rank in ranks if rank) / len(ranks)


def build_report(outcomes: dict[str, list[Outcome]], document_count: int, chunk_count: int) -> str:
    items = [outcome.item for outcome in outcomes["Hybrid"]]
    unreviewed = sum(item["needs_manual_review"] for item in items)
    lines = [
        "# Retrieval evaluation",
        "",
        f"Run on {date.today():%d %B %Y} with {len(items)} questions over "
        f"{document_count} documents ({chunk_count} chunks), retrieving the top {TOP_K}.",
        "",
    ]
    if unreviewed:
        lines += [
            f"> **{unreviewed} of {len(items)} questions still need manual review.** They were "
            "generated from the documents, so treat these results as provisional.",
            "",
        ]
    lines += [
        "## Summary",
        "",
        f"| Method | Right document in top {TOP_K} | Right clause in top {TOP_K} "
        "| Right clause first | Clause MRR |",
        "|---|---|---|---|---|",
        *(summary_row(method, results) for method, results in outcomes.items()),
        "",
        "## Hybrid results by question",
        "",
        "| # | Question | Expected document | Document rank | Clause rank |",
        "|---|---|---|---|---|",
        *(question_row(outcome) for outcome in outcomes["Hybrid"]),
        "",
        f"## Clauses hybrid search missed in the top {TOP_K}",
        "",
        *(missed_lines(outcomes["Hybrid"]) or ["None."]),
        "",
    ]
    return "\n".join(lines)


def summary_row(method: str, outcomes: list[Outcome]) -> str:
    document_ranks = [outcome.document_rank for outcome in outcomes]
    clause_ranks = [outcome.clause_rank for outcome in outcomes]
    cells = [
        method,
        format_rate(count_hits(document_ranks), len(outcomes)),
        format_rate(count_hits(clause_ranks), len(outcomes)),
        format_rate(count_hits(clause_ranks, limit=1), len(outcomes)),
        f"{mean_reciprocal_rank(clause_ranks):.2f}",
    ]
    return f"| {' | '.join(cells)} |"


def format_rate(hits: int, total: int) -> str:
    return f"{hits}/{total} ({hits / total:.0%})"


def question_row(outcome: Outcome) -> str:
    item = outcome.item
    document = Path(item["expected_document"]).stem.replace("_", " ").replace("-", " ")
    return (
        f"| {item['id']} | {item['question']} | {document} "
        f"| {outcome.document_rank or 'miss'} | {outcome.clause_rank or 'miss'} |"
    )


def missed_lines(outcomes: list[Outcome]) -> list[str]:
    return [
        f"- **{outcome.item['question']}** Expected {outcome.item['expected_section']}. "
        f"Top result was {outcome.top_source}."
        for outcome in outcomes
        if outcome.clause_rank is None
    ]


def main() -> int:
    items = json.loads(EVAL_SET.read_text(encoding="utf-8"))["items"]
    with SessionLocal() as session:
        document_count = session.scalar(select(func.count(Document.id)))
        if not document_count:
            print("No documents found. Run scripts/ingest.py first.")
            return 1
        chunk_count = session.scalar(select(func.count(Chunk.id)))
        outcomes = {
            method: [evaluate_item(session, item, weight) for item in items]
            for method, weight in METHODS.items()
        }

    report = build_report(outcomes, document_count, chunk_count)
    REPORT.write_text(report, encoding="utf-8")
    print(report.split("## Hybrid results")[0])
    print(f"Full report: {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
