import pytest

from app.services.validator import check_answer_type, is_greeting, is_quoted


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("Hello!", True),
        ("  thank   you :) ", True),
        ("What can you do?", True),
        ("hello, what is CRR?", False),
        ("What is CRR?", False),
        ("???", False),
    ],
)
def test_greetings_are_recognised_without_the_llm(message, expected):
    assert is_greeting(message) is expected


@pytest.mark.parametrize(
    ("answer_type", "answer", "is_sourced", "has_filters", "expected"),
    [
        ("documents", "Yes [1].", True, True, "documents"),
        ("documents", "Yes.", False, False, "not_found"),
        ("general", "Yes.", False, False, "general"),
        ("general", "Yes.", False, True, "not_found"),
        ("general", "", False, False, "not_found"),
        ("off_topic", "", False, True, "off_topic"),
        ("not_found", "Yes [1].", True, False, "not_found"),
    ],
)
def test_unsupported_answers_are_rejected(answer_type, answer, is_sourced, has_filters, expected):
    assert check_answer_type(answer_type, answer, is_sourced, has_filters) == expected


@pytest.mark.parametrize(
    ("evidence", "expected"),
    [
        ("Shall maintain a minimum capital ratio of 9 per cent", True),
        ("shall maintain a minimum\ncapital ratio of 9 per cent.", True),
        ("shall maintain a minimum capital ratio of 12 per cent", False),
        ("9 per cent", True),
        ("per cen", False),
        ("Banks must hold gold", False),
        (" ", False),
    ],
)
def test_evidence_must_be_copied_from_a_source(evidence, expected):
    source = "A bank shall maintain a minimum capital ratio of 9 per cent."

    assert is_quoted(evidence, ["Unrelated text.", source]) is expected
