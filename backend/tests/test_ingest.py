import pytest
from sqlalchemy import func, select

from app.models import Chunk, Document
from app.services.chunker import Chunk as TextChunk
from scripts import ingest
from scripts.ingest import FileMetadata, IngestionError, ingest_file, read_metadata
from tests.conftest import make_embedding


@pytest.fixture
def pdf(tmp_path, monkeypatch):
    text_chunk = TextChunk("Chapter I", 1, 1, 1, "Rule text.", 2)
    monkeypatch.setattr(ingest, "build_chunks", lambda path, title: ([text_chunk], 1))
    monkeypatch.setattr(ingest, "embed_texts", lambda texts: [make_embedding(1.0) for _ in texts])
    path = tmp_path / "RBI_2025_Test-Directions.pdf"
    path.write_bytes(b"first version")
    return path


def test_metadata_comes_from_the_filename(tmp_path):
    metadata = read_metadata(tmp_path / "bis_2017_Basel-III_Reforms.pdf")

    assert metadata == FileMetadata(regulator="BIS", year=2017, title="Basel III Reforms")


@pytest.mark.parametrize("name", ["notes.pdf", "SEC_2020_Rules.pdf", "RBI_20_Rules.pdf"])
def test_bad_filenames_are_rejected(tmp_path, name):
    with pytest.raises(IngestionError):
        read_metadata(tmp_path / name)


def test_same_file_is_skipped(session, pdf):
    assert ingest_file(session, pdf).startswith("ingested")
    assert ingest_file(session, pdf).startswith("skipped")
    assert session.scalar(select(func.count(Document.id))) == 1


def test_changed_file_replaces_the_old_version(session, pdf):
    ingest_file(session, pdf)
    pdf.write_bytes(b"second version")

    assert ingest_file(session, pdf).startswith("updated")
    assert session.scalar(select(func.count(Document.id))) == 1
    assert session.scalar(select(func.count(Chunk.id))) == 1
