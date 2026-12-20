import pytest
from pydantic import BaseModel, SecretStr

from app.config import settings
from app.services import llm
from app.services.llm import (
    LLMError,
    LLMUnavailableError,
    generate,
    generate_structured,
    select_provider,
)


@pytest.fixture
def configure(monkeypatch):
    def set_values(provider=None, anthropic=None, google=None):
        monkeypatch.setattr(settings, "llm_provider", provider)
        monkeypatch.setattr(settings, "anthropic_api_key", anthropic and SecretStr(anthropic))
        monkeypatch.setattr(settings, "google_api_key", google and SecretStr(google))

    return set_values


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ({"anthropic": "key"}, "anthropic"),
        ({"google": "key"}, "google"),
        ({"anthropic": "key", "google": "key"}, "anthropic"),
        ({"provider": "google", "anthropic": "key", "google": "key"}, "google"),
    ],
)
def test_provider_follows_the_available_key(configure, values, expected):
    configure(**values)

    assert select_provider() == expected


@pytest.mark.parametrize("values", [{}, {"provider": "google", "anthropic": "key"}])
def test_missing_key_is_reported(configure, values):
    configure(**values)

    with pytest.raises(LLMUnavailableError):
        select_provider()


@pytest.mark.parametrize(
    ("status", "expected"),
    [(429, LLMUnavailableError), (503, LLMUnavailableError), (400, LLMError)],
)
def test_provider_errors_are_translated(monkeypatch, status, expected):
    class ProviderError(Exception):
        code = status

    class FailingModel:
        def invoke(self, messages):
            raise ProviderError("secret provider detail")

        def with_structured_output(self, schema, method):
            return self

    monkeypatch.setattr(llm, "get_chat_model", FailingModel)

    for call in (
        lambda: generate("system", "user"),
        lambda: generate_structured("system", "user", BaseModel),
    ):
        with pytest.raises(LLMError) as caught:
            call()

        assert type(caught.value) is expected
        assert "secret" not in str(caught.value)
