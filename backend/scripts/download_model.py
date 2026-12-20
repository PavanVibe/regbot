from huggingface_hub import snapshot_download

from app.services.embeddings import BUNDLED_MODEL, MODEL_NAME

snapshot_download(
    MODEL_NAME,
    local_dir=BUNDLED_MODEL,
    allow_patterns=["*.json", "*.txt", "model.safetensors", "1_Pooling/*"],
)
