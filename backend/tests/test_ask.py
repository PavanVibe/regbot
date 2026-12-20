from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.config import settings
from app.main import app
from app.models import ChatMessage
from app.services.llm import LLMError, LLMUnavailableError
from app.services.rag import GREETING_ANSWER, NOT_FOUND_ANSWER, Reply
from app.services.retriever import search
from app.vercel import app as vercel_app

QUESTION = "What is the minimum capital ratio?"


@pytest.fixture
def documents(add_document, query_embedding):
    add_document("Capital Directions", "RBI", 2025, "The minimum capital ratio is 9 per cent.")
    add_document("Basel Framework", "BIS", 2011, "The minimum capital ratio is 8 per cent.")


@pytest.fixture
def llm(monkeypatch):
    class FakeLLM:
        error = None

        def __init__(self):
            self.prompts = []
            self.set_reply("documents", "The minimum is 9 per cent [1].")

        def set_reply(self, type, answer="", question="", evidence=None, redirect=""):
            self.reply = Reply(
                question=question,
                evidence="The minimum capital ratio is" if evidence is None else evidence,
                type=type,
                answer=answer,
                redirect=redirect,
            )

        def __call__(self, system_prompt: str, user_prompt: str, schema: type[Reply]) -> Reply:
            if self.error:
                raise self.error
            self.prompts.append(user_prompt)
            return self.reply

    fake = FakeLLM()
    monkeypatch.setattr("app.services.rag.generate_structured", fake)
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
    llm.set_reply("documents", "First [2]. Second [1, 2]. Invented [7].")

    body = client.post("/ask", json={"question": QUESTION}).json()

    assert body["answer"] == "First [1]. Second [2][1]. Invented ."
    assert [citation["number"] for citation in body["citations"]] == [1, 2]


@pytest.mark.parametrize(
    ("answer_type", "answer"),
    [
        ("not_found", ""),
        ("not_found", "It is 9 per cent [1]."),
        ("documents", ""),
        ("documents", "It is 9 per cent."),
        ("documents", "It is 9 per cent [7]."),
        ("general", ""),
    ],
)
def test_unsupported_replies_become_not_found(client, documents, llm, answer_type, answer):
    llm.set_reply(answer_type, answer)

    body = client.post("/ask", json={"question": QUESTION}).json()

    assert body["answer"] == NOT_FOUND_ANSWER
    assert body["answer_type"] == "not_found"
    assert body["citations"] == []
    assert body["confidence"] == "none"


def test_answer_with_invented_evidence_is_rejected(client, documents, llm):
    llm.set_reply("documents", "It is 12 per cent [1].", evidence="The ratio is 12 per cent.")

    body = client.post("/ask", json={"question": QUESTION}).json()

    assert body["answer_type"] == "not_found"


def test_general_answer_has_no_citations(client, documents, llm, query_embedding):
    query_embedding(0.0, 1.0)
    llm.set_reply("general", "RBI is India's central bank [1].")

    body = client.post("/ask", json={"question": "Who regulates NBFCs?"}).json()

    assert body["answer_type"] == "general"
    assert body["answer"] == "RBI is India's central bank ."
    assert body["citations"] == []
    assert body["confidence"] == "none"
    assert "<sources>\nNone\n</sources>" in llm.prompts[0]


def test_filtered_question_never_gets_a_general_answer(client, documents, llm):
    llm.set_reply("general", "A general answer.")

    body = client.post("/ask", json={"question": QUESTION, "filters": {"year_to": 2020}}).json()

    assert body["answer_type"] == "not_found"


@pytest.mark.parametrize(
    ("redirect", "ending"), [(" a recipe website. ", "try a recipe website."), ("", "standards.")]
)
def test_off_topic_question_is_redirected_without_an_answer(
    client, documents, llm, redirect, ending
):
    llm.set_reply("off_topic", "Fry the onions first.", redirect=redirect)

    body = client.post("/ask", json={"question": "How do I cook biryani?"}).json()

    assert body["answer_type"] == "off_topic"
    assert body["answer"].startswith("This is not the right place")
    assert body["answer"].endswith(ending)
    assert "onions" not in body["answer"]


@pytest.mark.parametrize(("message", "calls"), [("Hello!", 0), ("hello my friend", 1)])
def test_greeting_explains_what_regbot_does(client, llm, query_embedding, message, calls):
    llm.set_reply("greeting")

    body = client.post("/ask", json={"question": message}).json()

    assert (body["answer_type"], body["answer"]) == ("greeting", GREETING_ANSWER)
    assert len(llm.prompts) == calls


def test_each_question_takes_one_llm_call(client, documents, llm):
    chat_id = str(uuid4())
    for question in (QUESTION, "and for BIS?"):
        client.post("/ask", json={"question": question, "chat_id": chat_id})

    assert len(llm.prompts) == 2


def test_follow_up_is_searched_with_the_previous_question(client, documents, llm, monkeypatch):
    searched = []

    def spy(session, question, filters):
        searched.append(question)
        return search(session, question, filters)

    monkeypatch.setattr("app.services.rag.search", spy)
    chat_id = str(uuid4())
    full_question = "What is the minimum capital ratio for BIS?"
    client.post("/ask", json={"question": QUESTION, "chat_id": chat_id})
    llm.set_reply("documents", "It is 8 per cent [1].", question=full_question)

    body = client.post("/ask", json={"question": "and for BIS?", "chat_id": chat_id}).json()
    client.post("/ask", json={"question": "why?", "chat_id": chat_id})

    assert body["searched_question"] == full_question
    assert searched == [
        QUESTION,
        "and for BIS?",
        f"{QUESTION} and for BIS?",
        "why?",
        f"{full_question} why?",
    ]
    assert llm.prompts[1].count("The minimum capital ratio is 9 per cent.") == 1
    assert f"User: {QUESTION}\nRegBot: The minimum is 9 per cent" in llm.prompts[1]
    assert f"User: {full_question}" in llm.prompts[2]


def test_first_question_is_never_shown_as_rewritten(client, documents, llm):
    llm.set_reply("documents", "It is 9 per cent [1].", question="Something else?")

    body = client.post("/ask", json={"question": QUESTION}).json()

    assert body["searched_question"] is None


def test_memory_is_limited_to_the_chat_and_its_last_three_turns(client, documents, llm):
    chat_id = str(uuid4())
    for number in range(5):
        client.post("/ask", json={"question": f"Question {number}", "chat_id": chat_id})
    client.post("/ask", json={"question": "New chat", "chat_id": str(uuid4())})
    TestClient(app).post("/ask", json={"question": "Other browser", "chat_id": chat_id})

    remembered = [
        [number for number in range(5) if f"User: Question {number}" in prompt]
        for prompt in llm.prompts
    ]
    assert remembered[4:] == [[1, 2, 3], [], []]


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
