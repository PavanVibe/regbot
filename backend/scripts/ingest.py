import argparse
import hashlib
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.database import SessionLocal, init_db
from app.services.chunker import Chunk, chunk_sections
from app.services.embeddings import count_tokens, embed_texts
from app.services.pdf_parser import parse_pdf
from app.services.section_parser import parse_sections

DEFAULT_SOURCE = Path("/data/raw")
FILENAME = re.compile(r"^(RBI|BIS)_(\d{4})_(.+)\.pdf$", re.IGNORECASE)


class IngestionError(Exception):
    pass


@dataclass(frozen=True)
class FileMetadata:
    regulator: str
    year: int
    title: str


def read_metadata(path: Path) -> FileMetadata:
    match = FILENAME.match(path.name)
    if not match:
        raise IngestionError("filename must look like RBI_2025_Document-Title.pdf")
    regulator, year, title = match.groups()
    return FileMetadata(regulator.upper(), int(year), re.sub(r"[-_]+", " ", title).strip())


def hash_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_chunks(path: Path, title: str) -> tuple[list[Chunk], int]:
    parsed = parse_pdf(path)
    chunks = chunk_sections(parse_sections(parsed.lines, parsed.bookmarks), title, count_tokens)
    if not chunks:
        raise IngestionError("no text found, the PDF may be a scan")
    return chunks, parsed.page_count


def ingest_file(session: Session, path: Path) -> str:
    metadata = read_metadata(path)
    file_hash = hash_file(path)
    if session.scalar(select(models.Document.id).where(models.Document.file_hash == file_hash)):
        return "skipped (already ingested)"

    chunks, page_count = build_chunks(path, metadata.title)
    embeddings = embed_texts([chunk.embedding_text(metadata.title) for chunk in chunks])

    previous = session.scalars(
        select(models.Document).where(models.Document.filename == path.name)
    ).all()
    for document in previous:
        session.delete(document)
    session.flush()

    session.add(
        models.Document(
            title=metadata.title,
            regulator=metadata.regulator,
            year=metadata.year,
            filename=path.name,
            file_hash=file_hash,
            page_count=page_count,
            chunks=[
                models.Chunk(
                    chunk_index=index,
                    section_path=chunk.section_path,
                    part_number=chunk.part_number,
                    page_start=chunk.page_start,
                    page_end=chunk.page_end,
                    content=chunk.content,
                    token_count=chunk.token_count,
                    embedding=embedding,
                )
                for index, (chunk, embedding) in enumerate(zip(chunks, embeddings, strict=True))
            ],
        )
    )
    session.commit()
    action = "updated" if previous else "ingested"
    return f"{action} ({page_count} pages, {len(chunks)} chunks)"


def preview_file(path: Path) -> str:
    chunks, page_count = build_chunks(path, read_metadata(path).title)
    lines = [f"{page_count} pages, {len(chunks)} chunks"]
    for chunk in chunks:
        part = f" [part {chunk.part_number}]" if chunk.part_number > 1 else ""
        lines.append(
            f"  p.{chunk.page_start}-{chunk.page_end} {chunk.token_count:>3} tokens  "
            f"{chunk.section_path or '(no heading)'}{part}"
        )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Load regulation PDFs into the database")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--only", default="", help="process filenames containing this text")
    parser.add_argument("--preview", action="store_true", help="show sections without saving")
    args = parser.parse_args()

    paths = sorted(
        path
        for path in args.source.iterdir()
        if path.suffix.lower() == ".pdf" and args.only.lower() in path.name.lower()
    )
    if not paths:
        print(f"No matching PDFs in {args.source}")
        return 1
    if not args.preview:
        init_db()

    failures = 0
    for path in paths:
        try:
            if args.preview:
                result = preview_file(path)
            else:
                with SessionLocal() as session:
                    result = ingest_file(session, path)
        except Exception as error:
            failures += 1
            result = f"FAILED: {error}"
        print(f"{path.name}: {result}", flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
