import os

TEST_DATABASE = "regbot_test"
os.environ["POSTGRES_DB"] = TEST_DATABASE

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, text

from app.config import settings
from app.database import SessionLocal, engine, init_db
from app.main import app
from app.models import EMBEDDING_DIMENSIONS, ChatMessage, Chunk, DailyUsage, Document


def make_embedding(*values: float) -> list[float]:
    return [*values, *[0.0] * (EMBEDDING_DIMENSIONS - len(values))]


@pytest.fixture(scope="session")
def database():
    assert engine.url.database == TEST_DATABASE
    admin_url = settings.sqlalchemy_url.set(database="postgres")
    admin = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE IF EXISTS {TEST_DATABASE} WITH (FORCE)"))
        connection.execute(text(f"CREATE DATABASE {TEST_DATABASE}"))
    init_db()
    yield
    engine.dispose()
    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE {TEST_DATABASE} WITH (FORCE)"))
    admin.dispose()


@pytest.fixture
def session(database):
    with SessionLocal() as session:
        yield session
        session.rollback()
        session.execute(delete(Document))
        session.execute(delete(ChatMessage))
        session.execute(delete(DailyUsage))
        session.commit()


@pytest.fixture
def client(session):
    return TestClient(app)


@pytest.fixture
def add_document(session):
    def add(title: str, regulator: str, year: int, *contents: str, embedding=None) -> Document:
        document = Document(
            title=title,
            regulator=regulator,
            year=year,
            filename=f"{regulator}_{year}_{title}.pdf",
            file_hash=title,
            page_count=10,
            chunks=[
                Chunk(
                    chunk_index=index,
                    section_path=f"Chapter I > Paragraph {index + 1}",
                    page_start=index + 1,
                    page_end=index + 1,
                    content=content,
                    token_count=len(content.split()),
                    embedding=embedding or make_embedding(1.0),
                )
                for index, content in enumerate(contents)
            ],
        )
        session.add(document)
        session.commit()
        return document

    return add


@pytest.fixture
def query_embedding(monkeypatch):
    def set_embedding(*values: float) -> None:
        monkeypatch.setattr(
            "app.services.retriever.embed_query", lambda question: make_embedding(*values)
        )

    set_embedding(1.0)
    return set_embedding
