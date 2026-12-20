from functools import lru_cache

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from app.config import settings

MAX_OUTPUT_TOKENS = 8000
TIMEOUT_SECONDS = 30
MAX_RETRIES = 2
UNAVAILABLE_MESSAGES = {
    429: "The language model's usage limit has been reached. Please try again later.",
    503: "The language model is busy right now. Please try again in a moment.",
    504: "The language model took too long to respond. Please try again.",
    529: "The language model is busy right now. Please try again in a moment.",
}


class LLMError(Exception):
    pass


class LLMUnavailableError(LLMError):
    pass


def generate(system_prompt: str, user_prompt: str) -> str:
    model = get_chat_model()
    try:
        response = model.invoke([SystemMessage(system_prompt), HumanMessage(user_prompt)])
    except Exception as error:
        status = getattr(error, "status_code", None) or getattr(error, "code", None)
        if status in UNAVAILABLE_MESSAGES:
            raise LLMUnavailableError(UNAVAILABLE_MESSAGES[status]) from error
        raise LLMError("The language model request failed") from error
    return response.text.strip()


@lru_cache
def get_chat_model() -> BaseChatModel:
    provider = select_provider()
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=settings.anthropic_model,
            api_key=settings.anthropic_api_key,
            max_tokens=MAX_OUTPUT_TOKENS,
            timeout=TIMEOUT_SECONDS,
            max_retries=MAX_RETRIES,
        )

    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(
        model=settings.google_model,
        api_key=settings.google_api_key,
        max_output_tokens=MAX_OUTPUT_TOKENS,
        timeout=TIMEOUT_SECONDS,
        max_retries=MAX_RETRIES,
    )


def select_provider() -> str:
    keys = {
        "anthropic": settings.anthropic_api_key,
        "google": settings.google_api_key,
    }
    if settings.llm_provider:
        if not keys[settings.llm_provider]:
            raise LLMUnavailableError(
                f"LLM_PROVIDER is {settings.llm_provider} but its API key is missing"
            )
        return settings.llm_provider
    for provider, key in keys.items():
        if key:
            return provider
    raise LLMUnavailableError("Set ANTHROPIC_API_KEY or GOOGLE_API_KEY in .env")
