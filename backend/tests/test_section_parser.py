from app.services.pdf_parser import Bookmark, Line
from app.services.section_parser import parse_sections


def make_lines(*texts: str, page: int = 1) -> list[Line]:
    return [Line(text, page) for text in texts]


def summarize(sections):
    return [(section.path, section.clause) for section in sections]


def test_bookmarks_define_the_heading_path():
    lines = make_lines(
        "Chapter I – General",
        "A. Scope",
        "1. These rules apply to banks.",
        "B. Definitions of terms used",
        "in these rules",
        "2. A bank means a banking company.",
        "Chapter II – Capital",
        "3. Banks shall hold capital.",
    )
    bookmarks = [
        Bookmark("Chapter I – General", 1, 0),
        Bookmark("A. Scope", 1, 1),
        Bookmark("B. Definitions of terms used in these rules", 1, 1),
        Bookmark("Chapter II – Capital", 1, 0),
    ]

    assert summarize(parse_sections(lines, bookmarks)) == [
        (("Chapter I – General", "A. Scope"), "1"),
        (("Chapter I – General", "B. Definitions of terms used in these rules"), "2"),
        (("Chapter II – Capital",), "3"),
    ]


def test_headings_are_detected_without_bookmarks():
    lines = make_lines(
        "Chapter I – General",
        "A. Scope of rules",
        "1. These rules apply to banks.",
        "Chapter IX of these rules does not apply here.",
        "Chapter II – Capital",
        "2. Banks shall hold capital.",
    )

    assert summarize(parse_sections(lines, [])) == [
        (("Chapter I – General", "A. Scope of rules"), "1"),
        (("Chapter II – Capital",), "2"),
    ]


def test_numbered_list_inside_a_clause_does_not_start_new_clauses():
    lines = make_lines(
        *[f"{number}. Clause text." for number in range(1, 6)],
        "1. First list item",
        "2. Second list item",
        "6. Next clause.",
    )

    sections = parse_sections(lines, [])

    assert [section.clause for section in sections] == ["1", "2", "3", "4", "5", "6"]
    assert len(sections[4].lines) == 3


def test_clause_numbers_can_restart_in_an_annex():
    lines = make_lines("1. One.", "2. Two.", "3. Three.", "1. Annex one.", "2. Annex two.")

    assert [section.clause for section in parse_sections(lines, [])] == ["1", "2", "3", "1", "2"]


def test_inserted_clauses_keep_their_letter():
    lines = make_lines("1. One.", "2. Two.", "2A. Inserted later.", "3. Three.")

    assert [section.clause for section in parse_sections(lines, [])] == ["1", "2", "2A", "3"]
