import re
from dataclasses import dataclass, field

from app.services.pdf_parser import Bookmark, Line

CHAPTER_HEADING = re.compile(
    r"^(chapter|annex|annexure|appendix|part)\s*[-–—]?\s*([IVXLC]+[A-Z]?|\d+|[A-Z])"
    r"(\s*[-–—:]\s*\S.*|\s+[A-Z].*)?$",
    re.IGNORECASE,
)
LETTER_HEADING = re.compile(r"^([A-Z])\.\s*[A-Z].{2,100}$")
CLAUSE = re.compile(r"^(\d{1,3})([A-Z]?)\.\s+\S")

MIN_BOOKMARK_HEADINGS = 3
MAX_HEADING_LINES = 4
MAX_CLAUSE_GAP = 12
CONTENTS_TITLES = {"contents", "tableofcontents"}


@dataclass(frozen=True)
class Heading:
    title: str
    depth: int
    line_count: int


@dataclass
class Section:
    path: tuple[str, ...]
    clause: str | None
    lines: list[Line] = field(default_factory=list)


def parse_sections(lines: list[Line], bookmarks: list[Bookmark]) -> list[Section]:
    headings = headings_from_bookmarks(lines, bookmarks)
    if len(headings) < MIN_BOOKMARK_HEADINGS:
        headings = headings_from_patterns(lines)
    clauses = find_clauses(lines, headings)

    sections = [Section(path=(), clause=None)]
    open_headings: list[Heading] = []
    index = 0
    while index < len(lines):
        heading = headings.get(index)
        if heading:
            open_headings = [h for h in open_headings if h.depth < heading.depth] + [heading]
            sections.append(Section(path=titles(open_headings), clause=None))
            index += heading.line_count
            continue
        if index in clauses:
            sections.append(Section(path=titles(open_headings), clause=clauses[index]))
        sections[-1].lines.append(lines[index])
        index += 1
    return [section for section in sections if section.lines]


def titles(headings: list[Heading]) -> tuple[str, ...]:
    return tuple(heading.title for heading in headings)


def headings_from_bookmarks(
    lines: list[Line], bookmarks: list[Bookmark]
) -> dict[int, Heading]:
    indexes_by_page: dict[int, list[int]] = {}
    for index, line in enumerate(lines):
        indexes_by_page.setdefault(line.page, []).append(index)

    headings: dict[int, Heading] = {}
    for bookmark in bookmarks:
        target = normalize(bookmark.title)
        if not target or target in CONTENTS_TITLES:
            continue
        for index in indexes_by_page.get(bookmark.page, []):
            line_count = match_heading(lines, index, target)
            if line_count and index not in headings:
                headings[index] = Heading(bookmark.title, bookmark.depth, line_count)
                break
    return headings


def match_heading(lines: list[Line], start: int, target: str) -> int | None:
    combined = ""
    for offset, line in enumerate(lines[start : start + MAX_HEADING_LINES], start=1):
        combined += normalize(line.text)
        if combined == target:
            return offset
        if not target.startswith(combined):
            return None
    return None


def normalize(text: str) -> str:
    return re.sub(r"[\W_]+", "", text).lower()


def headings_from_patterns(lines: list[Line]) -> dict[int, Heading]:
    headings = {}
    next_letter = "A"
    for index, line in enumerate(lines):
        if CHAPTER_HEADING.match(line.text) and starts_paragraph(lines, index):
            headings[index] = Heading(line.text, 0, 1)
            next_letter = "A"
            continue
        letter = LETTER_HEADING.match(line.text)
        if letter and letter.group(1) == next_letter:
            headings[index] = Heading(line.text, 1, 1)
            next_letter = chr(ord(next_letter) + 1)
    return headings


def starts_paragraph(lines: list[Line], index: int) -> bool:
    return index == 0 or lines[index - 1].text.endswith((".", ":", ";", "]"))


def find_clauses(lines: list[Line], headings: dict[int, Heading]) -> dict[int, str]:
    candidates = []
    for index, line in enumerate(lines):
        match = CLAUSE.match(line.text)
        if match and index not in headings:
            candidates.append((index, int(match.group(1)), match.group(2)))

    clauses = {}
    last = 0
    for position, (index, number, suffix) in enumerate(candidates):
        upcoming = numbers_until_restart(candidates[position + 1 :])
        if is_next_clause(number, suffix, last, upcoming):
            clauses[index] = f"{number}{suffix}"
            last = number
    return clauses


def numbers_until_restart(candidates: list[tuple[int, int, str]]) -> set[int]:
    numbers = set()
    for _, number, _ in candidates:
        if number == 1:
            break
        numbers.add(number)
    return numbers


def is_next_clause(number: int, suffix: str, last: int, upcoming: set[int]) -> bool:
    expected = last + 1
    if suffix:
        return last <= number <= last + MAX_CLAUSE_GAP
    if number == expected:
        return True
    if expected in upcoming:
        return False
    return number == 1 or expected < number <= last + MAX_CLAUSE_GAP
