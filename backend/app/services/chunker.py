import re
from collections.abc import Callable
from dataclasses import dataclass
from itertools import pairwise

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.services.pdf_parser import Line
from app.services.section_parser import Section

TokenCounter = Callable[[str], int]

MAX_TOKENS = 480
MIN_TOKENS = 80
MAX_OVERLAP_TOKENS = 100
MAX_PATH_TOKENS = 120
SHORT_LINE_LENGTH = 60
MIN_LETTERS = 15

UNIT_START = re.compile(
    r"^(\(([a-z]{1,5}|[A-Z]|\d{1,2})\)|[•●▪o]\s|[-–]\s|Explanation\b|Provided\b|Note\b)"
)
SENTENCE_END = re.compile(r"(?<=[.;:])\s+(?=[A-Z(•“‘\"'])")


@dataclass(frozen=True)
class Unit:
    text: str
    page_start: int
    page_end: int


@dataclass(frozen=True)
class Chunk:
    section_path: str | None
    part_number: int
    page_start: int
    page_end: int
    content: str
    token_count: int

    def embedding_text(self, document_title: str) -> str:
        heading = " > ".join(filter(None, [document_title, self.section_path]))
        return f"{heading}\n{self.content}"


@dataclass
class SectionGroup:
    path: tuple[str, ...]
    clauses: list[str]
    units: list[Unit]


def chunk_sections(
    sections: list[Section], document_title: str, count_tokens: TokenCounter
) -> list[Chunk]:
    chunks = []
    for group in merge_small_sections(sections, count_tokens):
        path = section_label(group, document_title, count_tokens)
        heading = " > ".join(filter(None, [document_title, path]))
        budget = MAX_TOKENS - count_tokens(heading)
        for part_number, units in enumerate(
            split_units(group.units, budget, count_tokens), start=1
        ):
            content = join_units(units)
            chunks.append(
                Chunk(
                    section_path=path,
                    part_number=part_number,
                    page_start=min(unit.page_start for unit in units),
                    page_end=max(unit.page_end for unit in units),
                    content=content,
                    token_count=count_tokens(f"{heading}\n{content}"),
                )
            )
    return chunks


def merge_small_sections(sections: list[Section], count_tokens: TokenCounter) -> list[SectionGroup]:
    groups: list[SectionGroup] = []
    sizes: list[int] = []
    for section in sections:
        units = build_units(section.lines)
        if count_letters(units) < MIN_LETTERS:
            continue
        size = count_tokens(join_units(units))
        clauses = [section.clause] if section.clause else []
        if (
            groups
            and groups[-1].path == section.path
            and min(sizes[-1], size) < MIN_TOKENS
            and sizes[-1] + size <= MAX_TOKENS - MAX_PATH_TOKENS
        ):
            groups[-1].units.extend(units)
            groups[-1].clauses.extend(clauses)
            sizes[-1] += size
        else:
            groups.append(SectionGroup(section.path, clauses, units))
            sizes.append(size)
    return groups


def count_letters(units: list[Unit]) -> int:
    return sum(character.isalpha() for unit in units for character in unit.text)


def build_units(lines: list[Line]) -> list[Unit]:
    blocks: list[list[Line]] = []
    for line in lines:
        previous = blocks[-1][-1].text if blocks else ""
        ends_paragraph = previous.endswith(".") and len(previous) < SHORT_LINE_LENGTH
        if not blocks or UNIT_START.match(line.text) or ends_paragraph:
            blocks.append([line])
        else:
            blocks[-1].append(line)
    return [
        Unit(text=join_lines(block), page_start=block[0].page, page_end=block[-1].page)
        for block in blocks
    ]


def join_lines(lines: list[Line]) -> str:
    text = lines[0].text
    for previous, line in pairwise(lines):
        separator = "\n" if len(previous.text) < SHORT_LINE_LENGTH else " "
        text += separator + line.text
    return text


def join_units(units: list[Unit]) -> str:
    return "\n".join(unit.text for unit in units)


def section_label(
    group: SectionGroup, document_title: str, count_tokens: TokenCounter
) -> str | None:
    parts = list(group.path)
    if len(group.clauses) == 1:
        parts.append(f"Paragraph {group.clauses[0]}")
    elif group.clauses:
        parts.append(f"Paragraphs {group.clauses[0]}–{group.clauses[-1]}")
    while len(parts) > 1 and count_tokens(" > ".join([document_title, *parts])) > MAX_PATH_TOKENS:
        parts.pop(0)
    return " > ".join(parts) or None


def split_units(units: list[Unit], budget: int, count_tokens: TokenCounter) -> list[list[Unit]]:
    parts: list[list[Unit]] = []
    current: list[Unit] = []
    for unit in split_long_units(units, budget - MAX_OVERLAP_TOKENS, count_tokens):
        if current and count_tokens(join_units([*current, unit])) > budget:
            parts.append(current)
            current = overlap_from(current[-1], count_tokens)
        current.append(unit)
    if current:
        parts.append(current)
    return parts


def overlap_from(unit: Unit, count_tokens: TokenCounter) -> list[Unit]:
    if count_tokens(unit.text) <= MAX_OVERLAP_TOKENS:
        return [unit]
    last_sentence = SENTENCE_END.split(unit.text)[-1]
    if count_tokens(last_sentence) <= MAX_OVERLAP_TOKENS:
        return [Unit(last_sentence, unit.page_end, unit.page_end)]
    return []


def split_long_units(units: list[Unit], limit: int, count_tokens: TokenCounter) -> list[Unit]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=limit,
        chunk_overlap=0,
        length_function=count_tokens,
        separators=[r"\n", r"(?<=[.;:])\s+", r"\s+", ""],
        is_separator_regex=True,
        keep_separator="end",
    )
    result = []
    for unit in units:
        if count_tokens(unit.text) <= limit:
            result.append(unit)
        else:
            result.extend(
                Unit(text, unit.page_start, unit.page_end)
                for text in splitter.split_text(unit.text)
            )
    return result
