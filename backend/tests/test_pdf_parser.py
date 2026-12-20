from app.services.pdf_parser import clean_pages, split_lines


def test_removes_page_numbers_and_repeated_headers():
    pages = [["Basel III standard 1", f"Rule text {word}."] for word in ("one", "two", "three")]
    pages.append(["Final rule text.", "4"])

    texts = [line.text for line in clean_pages(pages)]

    assert texts == ["Rule text one.", "Rule text two.", "Rule text three.", "Final rule text."]


def test_drops_contents_pages_and_keeps_page_numbers_of_lines():
    contents = [f"Chapter {number} ........ {number}" for number in range(1, 5)]

    lines = clean_pages([contents, ["1. The first rule."]])

    assert [(line.text, line.page) for line in lines] == [("1. The first rule.", 2)]


def test_drops_amendment_notes_at_the_foot_of_a_page():
    page = [
        "A rule that applies.",
        "Another rule.",
        "1 Inserted with effect from July 1, 2026",
        "x",
    ]

    assert [line.text for line in clean_pages([page])] == ["A rule that applies.", "Another rule."]


def test_split_lines_collapses_spaces_and_skips_blank_lines():
    assert split_lines("  a   b \n\n c ") == ["a b", "c"]
