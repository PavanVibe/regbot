import pytest

from app.services.retriever import SearchFilters, expand_acronyms, search
from tests.conftest import make_embedding

RULE = "Banks shall maintain adequate capital at all times."


@pytest.fixture
def documents(add_document, query_embedding):
    add_document("Old Basel", "BIS", 2011, RULE)
    add_document("New Basel", "BIS", 2017, RULE)
    add_document("Capital Directions", "RBI", 2025, RULE)


@pytest.mark.parametrize(
    ("filters", "expected"),
    [
        (SearchFilters(), {"Old Basel", "New Basel", "Capital Directions"}),
        (SearchFilters(regulator="RBI"), {"Capital Directions"}),
        (SearchFilters(regulator="BIS"), {"Old Basel", "New Basel"}),
        (SearchFilters(year_from=2017), {"New Basel", "Capital Directions"}),
        (SearchFilters(year_to=2017), {"Old Basel", "New Basel"}),
        (SearchFilters(year_from=2012, year_to=2020), {"New Basel"}),
        (SearchFilters(regulator="RBI", year_to=2020), set()),
    ],
)
def test_filters(session, documents, filters, expected):
    results = search(session, "capital rules", filters)

    assert {result.document.title for result in results} == expected


def test_returns_at_most_five_results(session, add_document, query_embedding):
    add_document("Long", "RBI", 2025, *[f"{RULE} Version {number}." for number in range(8)])

    assert len(search(session, "capital")) == 5


def test_semantic_similarity_orders_results(session, add_document, query_embedding):
    add_document("Far", "RBI", 2025, RULE, embedding=make_embedding(0.0, 1.0))
    add_document("Near", "RBI", 2025, RULE, embedding=make_embedding(1.0))

    results = search(session, "unrelated wording")

    assert [result.document.title for result in results] == ["Near", "Far"]
    assert results[0].similarity == pytest.approx(1)


def test_exact_number_outranks_closer_meaning(session, add_document, query_embedding):
    add_document("Similar", "RBI", 2025, "The limit is 80 per cent.", embedding=make_embedding(1.0))
    add_document(
        "Exact", "RBI", 2025, "The limit is 72.5 per cent.", embedding=make_embedding(0.8, 0.6)
    )

    semantic = search(session, "Where is 72.5 used?", keyword_weight=0)
    hybrid = search(session, "Where is 72.5 used?")

    assert semantic[0].document.title == "Similar"
    assert hybrid[0].document.title == "Exact"


@pytest.mark.parametrize("number", ["50,000", "50000", "₹50,000"])
def test_numbers_match_with_or_without_commas(session, add_document, query_embedding, number):
    add_document("Other", "RBI", 2025, "Transactions above ₹10,000 are reported.")
    add_document("Match", "RBI", 2025, "Transactions above ₹50,000 are reported.")

    assert search(session, f"rule for {number}")[0].document.title == "Match"


def test_unknown_words_lower_the_score(session, add_document, query_embedding):
    add_document("Rules", "RBI", 2025, RULE, "Customers may open deposit accounts.")

    known = search(session, "capital")[0]
    partly_unknown = search(session, "capital biryani recipe")[0]

    assert partly_unknown.score < known.score


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("What is the LCR?", "What is the LCR (Liquidity Coverage Ratio)?"),
        ("when are npas upgraded", "when are npas (Non-Performing Asset) upgraded"),
        ("Is the Cash Reserve Ratio (CRR) fixed?", "Is the Cash Reserve Ratio (CRR) fixed?"),
        ("Can I buy a car?", "Can I buy a car?"),
    ],
)
def test_acronyms_are_spelled_out_for_search(text, expected):
    assert expand_acronyms(text) == expected
