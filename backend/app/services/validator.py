import re

from app.schemas import AnswerType

NOT_LETTERS = re.compile(r"[^a-z]+")
WORD = re.compile(r"\w+")
QUOTE_WINDOW = 4
MIN_QUOTE_MATCH = 0.7
GREETINGS = {
    "hi",
    "hii",
    "hello",
    "hey",
    "hi there",
    "hello there",
    "namaste",
    "good morning",
    "good afternoon",
    "good evening",
    "thanks",
    "thank you",
    "ok thanks",
    "ok thank you",
    "what can you do",
    "who are you",
    "help",
}


def is_greeting(message: str) -> bool:
    return NOT_LETTERS.sub(" ", message.casefold()).strip() in GREETINGS


def is_quoted(evidence: str, sources: list[str]) -> bool:
    words = WORD.findall(evidence.casefold())
    if not words:
        return False
    text = f" {' '.join(WORD.findall(' '.join(sources).casefold()))} "
    phrases = [
        " ".join(words[start : start + QUOTE_WINDOW])
        for start in range(max(1, len(words) - QUOTE_WINDOW + 1))
    ]
    found = sum(f" {phrase} " in text for phrase in phrases)
    return found / len(phrases) >= MIN_QUOTE_MATCH


def check_answer_type(
    answer_type: AnswerType, answer: str, is_sourced: bool, has_filters: bool
) -> AnswerType:
    is_unsupported = (
        (answer_type in ("documents", "general") and not answer)
        or (answer_type == "documents" and not is_sourced)
        or (answer_type == "general" and has_filters)
    )
    return "not_found" if is_unsupported else answer_type
