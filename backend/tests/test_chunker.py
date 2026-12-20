import pytest

from app.services.chunker import MAX_TOKENS, chunk_sections
from app.services.pdf_parser import Line
from app.services.section_parser import Section

TITLE = "Test Directions"


def count_words(text: str) -> int:
    return len(text.split())


def words(label: str, count: int) -> str:
    return " ".join(f"{label}{number}" for number in range(count))


def make_section(clause: str, *texts: str, path=("Chapter I",), page: int = 1) -> Section:
    return Section(path=path, clause=clause, lines=[Line(text, page) for text in texts])


def chunk(*sections: Section):
    return chunk_sections(list(sections), TITLE, count_words)


def test_each_section_becomes_one_chunk_without_overlap():
    first, second = chunk(
        make_section("1", words("alpha", 100)), make_section("2", words("beta", 100))
    )

    assert first.section_path == "Chapter I > Paragraph 1"
    assert second.section_path == "Chapter I > Paragraph 2"
    assert "beta" not in first.content
    assert "alpha" not in second.content


def test_long_section_is_split_at_sub_clauses_and_repeats_the_last_one():
    clauses = [f"({letter}) {words(letter, 90)}" for letter in "abcdefgh"]

    chunks = chunk(make_section("5", *clauses))

    assert len(chunks) > 1
    assert [item.part_number for item in chunks] == list(range(1, len(chunks) + 1))
    assert {item.section_path for item in chunks} == {"Chapter I > Paragraph 5"}
    for previous, current in zip(chunks, chunks[1:], strict=False):
        assert current.content.split("\n")[0] == previous.content.split("\n")[-1]


def test_long_sub_clause_repeats_only_its_last_sentence():
    long_clause = f"(a) {words('start', 250)}. The closing sentence is short."

    first, second = chunk(make_section("5", long_clause, f"(b) {words('next', 250)}"))

    assert first.content.endswith("The closing sentence is short.")
    assert second.content.startswith("The closing sentence is short.\n(b)")


@pytest.mark.parametrize("length", [10, 479, 2000])
def test_chunks_never_exceed_the_token_limit(length):
    chunks = chunk(make_section("1", words("text", length)))

    assert all(item.token_count <= MAX_TOKENS for item in chunks)
    joined = " ".join(item.content for item in chunks).split()
    assert set(joined) == set(words("text", length).split())


def test_small_sections_merge_only_under_the_same_heading():
    chunks = chunk(
        make_section("1", words("one", 20)),
        make_section("2", words("two", 20)),
        make_section("3", words("three", 20), path=("Chapter II",)),
    )

    assert [item.section_path for item in chunks] == [
        "Chapter I > Paragraphs 1–2",
        "Chapter II > Paragraph 3",
    ]


def test_page_range_covers_the_whole_section():
    section = Section(
        path=("Chapter I",), clause="1", lines=[Line(words("a", 60), 3), Line(words("b", 60), 4)]
    )

    (result,) = chunk(section)

    assert (result.page_start, result.page_end) == (3, 4)


def test_repealed_clauses_are_skipped():
    assert chunk(make_section("187", "187. *****")) == []


def test_embedding_text_includes_title_and_section():
    (result,) = chunk(make_section("1", words("alpha", 100)))

    assert result.embedding_text(TITLE).startswith("Test Directions > Chapter I > Paragraph 1\n")
