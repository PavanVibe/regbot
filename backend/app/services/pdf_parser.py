import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

TOC_ENTRY = re.compile(r"(\.{4,}|…{2,})\s*\d*\s*$")
PAGE_NUMBER = re.compile(r"^(page\s*)?(\d{1,3}|[ivxl]{1,6})$", re.IGNORECASE)
AMENDMENT_NOTE = re.compile(r"^\d{1,3}\s*(Inserted|Substituted|Deleted|Omitted|Amended|Modified)\b")
UNREADABLE = re.compile(r"[\u0900-\u097F\uFFFD]")
FOOTNOTE_MARK = re.compile(r"\s*\b\d{1,3}F\b|(?<=[a-z])\d{1,3}F\b")

TOC_PAGE_MIN_ENTRIES = 3
HEADER_FOOTER_LINES = 2
HEADER_FOOTER_MIN_PAGE_SHARE = 0.3


@dataclass(frozen=True)
class Line:
    text: str
    page: int


@dataclass(frozen=True)
class Bookmark:
    title: str
    page: int
    depth: int


@dataclass(frozen=True)
class ParsedPdf:
    lines: list[Line]
    bookmarks: list[Bookmark]
    page_count: int


def parse_pdf(path: Path) -> ParsedPdf:
    reader = PdfReader(path)
    pages = [split_lines(page.extract_text()) for page in reader.pages]
    return ParsedPdf(
        lines=clean_pages(pages),
        bookmarks=read_bookmarks(reader),
        page_count=len(pages),
    )


def split_lines(text: str) -> list[str]:
    lines = (" ".join(line.split()) for line in text.splitlines())
    return [line for line in lines if line]


def clean_pages(pages: list[list[str]]) -> list[Line]:
    repeated = find_repeated_edges(pages)
    cleaned = []
    for page_number, page in enumerate(pages, start=1):
        if sum(bool(TOC_ENTRY.search(line)) for line in page) >= TOC_PAGE_MIN_ENTRIES:
            continue
        for position, line in enumerate(page):
            if AMENDMENT_NOTE.match(line):
                break
            if is_edge(position, len(page)) and (
                PAGE_NUMBER.match(line) or without_digits(line) in repeated
            ):
                continue
            if TOC_ENTRY.search(line) or UNREADABLE.search(line):
                continue
            cleaned.append(Line(text=line, page=page_number))
    return cleaned


def find_repeated_edges(pages: list[list[str]]) -> set[str]:
    counts = Counter()
    for page in pages:
        edges = {
            without_digits(line)
            for position, line in enumerate(page)
            if is_edge(position, len(page))
        }
        counts.update(edge for edge in edges if len(edge) > 5)
    minimum = max(3, len(pages) * HEADER_FOOTER_MIN_PAGE_SHARE)
    return {text for text, count in counts.items() if count >= minimum}


def is_edge(position: int, line_count: int) -> bool:
    return position < HEADER_FOOTER_LINES or position >= line_count - HEADER_FOOTER_LINES


def without_digits(line: str) -> str:
    return re.sub(r"\d+", "", line).strip().lower()


def read_bookmarks(reader: PdfReader) -> list[Bookmark]:
    bookmarks = []

    def walk(items: list, depth: int) -> None:
        for item in items:
            if isinstance(item, list):
                walk(item, depth + 1)
                continue
            page_index = reader.get_destination_page_number(item)
            title = FOOTNOTE_MARK.sub("", " ".join(str(item.title).split()))
            if page_index is not None and page_index > 0 and title:
                bookmarks.append(Bookmark(title=title, page=page_index + 1, depth=depth))

    try:
        walk(reader.outline, 0)
    except PdfReadError:
        return []
    return bookmarks
