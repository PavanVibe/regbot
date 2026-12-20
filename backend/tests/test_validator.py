import pytest

from app.services import validator
from app.services.validator import Turn, ValidatedQuestion, validate_question


@pytest.fixture
def reply(monkeypatch):
    prompts = []

    def set_reply(**values):
        result = ValidatedQuestion(**{"topic": "banking", "question": "", "redirect": "", **values})

        def fake(system_prompt, user_prompt, schema):
            prompts.append(user_prompt)
            return result

        monkeypatch.setattr(validator, "generate_structured", fake)
        return prompts

    return set_reply


def test_conversation_is_sent_with_the_message(reply):
    prompts = reply(question="How often must KYC be updated for low-risk customers?")

    result = validate_question("what about low risk?", [Turn("KYC for high risk?", "x" * 5000)])

    assert result.question == "How often must KYC be updated for low-risk customers?"
    assert "User: KYC for high risk?" in prompts[0]
    assert "<message>\nwhat about low risk?\n</message>" in prompts[0]
    assert len(prompts[0]) < 1000


def test_empty_rewrite_falls_back_to_the_original_message(reply):
    reply(question="  ")

    assert validate_question("What is CRR?", []).question == "What is CRR?"


def test_redirect_is_cleaned_up(reply):
    reply(topic="off_topic", question="How do I cook?", redirect=" a recipe website. ")

    assert validate_question("How do I cook?", []).redirect == "a recipe website"
