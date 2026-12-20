from functools import lru_cache
from pathlib import Path

from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
BUNDLED_MODEL = Path(__file__).resolve().parents[2] / "model"
MAX_SEQUENCE_LENGTH = 512


@lru_cache
def get_model() -> SentenceTransformer:
    source = str(BUNDLED_MODEL) if BUNDLED_MODEL.exists() else MODEL_NAME
    model = SentenceTransformer(source, device="cpu")
    model.max_seq_length = MAX_SEQUENCE_LENGTH
    return model


def count_tokens(text: str) -> int:
    return len(get_model().tokenizer.encode(text, add_special_tokens=False, verbose=False))


def embed_texts(texts: list[str]) -> list[list[float]]:
    return get_model().encode(texts, batch_size=32, normalize_embeddings=True).tolist()


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]
