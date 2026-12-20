import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.config import settings
from app.main import app
from app.models import ChatMessage
from app.services.llm import LLMError, LLMUnavailableError
from app.services.rag import NOT_FOUND_ANSWER
from app.vercel import app as vercel_app

QUESTION = "What is the minimum capital ratio?"


@pytest.fixture
def documents(add_document, query_embedding):
    add_document("Capital Directions", "RBI", 2025, "The minimum capital ratio is 9 per cent.")
    add_document("Basel Framework", "BIS", 2011, "The minimum capital ratio is 8 per cent.")


@pytest.fixture
def llm(monkeypatch):
    class FakeLLM:
        reply = "The minimum is 9 per cent [1]."
        error = None
        prompts = []

        def __call__(self, system_prompt: str, user_prompt: str) -> str:
            self.prompts = [*self.prompts, user_prompt]
            if self.error:
                raise self.error
            return self.reply

    fake = FakeLLM()
    monkeypatch.setattr("app.services.rag.generate", fake)
    return fake


def count_messages(session) -> int:
    return session.scalar(select(func.count(ChatMessage.id)))


def test_returns_answer_with_citation_and_saves_it(client, documents, llm):
    response = client.post("/ask", json={"question": QUESTION, "filters": {"regulator": "RBI"}})

    body = response.json()
    assert response.status_code == 200
    assert body["answer"] == "The minimum is 9 per cent [1]."
    assert body["confidence"] == "high"
    assert body["citations"] == [
        {
            "number": 1,
            "doc_title": "Capital Directions",
            "regulator": "RBI",
            "year": 2025,
            "section": "Chapter I > Paragraph 1",
            "page": 1,
            "page_end": 1,
            "snippet": "The minimum capital ratio is 9 per cent.",
        }
    ]
    (saved,) = client.get("/history").json()
    assert saved["question"] == QUESTION
    assert saved["filters"]["regulator"] == "RBI"
    assert saved["citations"] == body["citations"]


def test_filters_limit_the_sources_sent_to_the_llm(client, documents, llm):
    client.post("/ask", json={"question": QUESTION, "filters": {"year_to": 2020}})

    assert "Basel Framework" in llm.prompts[0]
    assert "Capital Directions" not in llm.prompts[0]


def test_citations_are_renumbered_and_invalid_ones_removed(client, documents, llm):
    llm.reply = "First [2]. Second [1, 2]. Invented [7]."

    body = client.post("/ask", json={"question": QUESTION}).json()

    assert body["answer"] == "First [1]. Second [2][1]. Invented ."
    assert [citation["number"] for citation in body["citations"]] == [1, 2]


@pytest.mark.parametrize("reply", ["NOT_FOUND", "", "It is 9 per cent.", "It is 9 per cent [7]."])
def test_unsupported_replies_become_not_found(client, documents, llm, reply):
    llm.reply = reply

    body = client.post("/ask", json={"question": QUESTION}).json()

    assert body == {"answer": NOT_FOUND_ANSWER, "citations": [], "confidence": "none"}


def test_unrelated_question_is_refused_without_calling_the_llm(
    client, documents, llm, query_embedding
):
    query_embedding(0.0, 1.0)

    body = client.post("/ask", json={"question": "best biryani recipe"}).json()

    assert body["answer"] == NOT_FOUND_ANSWER
    assert llm.prompts == []


@pytest.mark.parametrize(
    ("error", "status"), [(LLMUnavailableError("Busy"), 503), (LLMError("Failed"), 502)]
)
def test_llm_failures_are_reported_and_not_saved(client, session, documents, llm, error, status):
    llm.error = error

    response = client.post("/ask", json={"question": QUESTION})

    assert response.status_code == status
    assert response.json()["detail"] == str(error)
    assert count_messages(session) == 0


@pytest.mark.parametrize(
    "payload",
    [
        {"question": "  "},
        {"question": "x" * 1001},
        {"question": QUESTION, "filters": {"regulator": "SEC"}},
        {"question": QUESTION, "filters": {"year_from": 2020, "year_to": 2010}},
    ],
)
def test_invalid_requests_are_rejected(client, llm, payload):
    assert client.post("/ask", json=payload).status_code == 422
    assert llm.prompts == []


def test_documents_lists_metadata(client, documents):
    body = client.get("/documents").json()

    assert [(item["title"], item["chunk_count"]) for item in body] == [
        ("Basel Framework", 1),
        ("Capital Directions", 1),
    ]
    assert "file_hash" not in body[0]


def test_history_is_private_to_each_browser(client, documents, llm):
    client.get("/history")
    client.post("/ask", json={"question": QUESTION})
    other_browser = TestClient(app)

    assert len(client.get("/history").json()) == 1
    assert other_browser.get("/history").json() == []


def test_daily_limit_blocks_every_browser(client, session, documents, llm, monkeypatch):
    monkeypatch.setattr(settings, "daily_question_limit", 2)
    client.post("/ask", json={"question": "x"})
    allowed = [client.post("/ask", json={"question": QUESTION}).status_code for _ in range(2)]

    blocked = TestClient(app).post("/ask", json={"question": QUESTION})

    assert allowed == [200, 200]
    assert blocked.status_code == 429
    assert "limit for today" in blocked.json()["detail"]
    assert len(llm.prompts) == 2
    assert count_messages(session) == 2


def test_vercel_app_serves_the_same_api_under_a_prefix(client, documents):
    hosted = TestClient(vercel_app)

    assert hosted.get("/api/documents").json() == client.get("/documents").json()
    assert hosted.get("/documents").status_code == 404
