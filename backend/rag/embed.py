"""
embed.py — Metin → embedding vektörü dönüşümü (Mistral embeddings API)

Modül olarak kullanım (index.py ve retrieve.py tarafından import edilir):
    from rag.embed import embed_passages, embed_query, embedding_dim

Standalone kullanım (chunks.json → embeddings.npy):
    python -m rag.embed

Config (.env'den):
    MISTRAL_API_KEY        (zorunlu — generate.py ile aynı anahtar)
    EMBEDDING_MODEL        Mistral embedding modeli (varsayılan: mistral-embed)
    EMBEDDING_BATCH_SIZE   Batch boyutu (varsayılan: 32)

NOT: Bu modül önceden `sentence-transformers` (+ PyTorch) ile yerel bir model
çalıştırıyordu. Render'ın ücretsiz planında (512MB RAM) bu model tek başına
belleği aşıp servisi OOM-kill ediyordu — API çağrısı yapan bu sürüm hem daha
hafif hem de ayrı bir Qdrant Cloud/GPU gerektirmiyor; tek bağımlılık zaten var
olan MISTRAL_API_KEY.
"""

import json
import logging
import os
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from mistralai import Mistral

load_dotenv(Path(__file__).parent.parent.parent / ".env")

log = logging.getLogger(__name__)

# --- Config ------------------------------------------------------------

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "mistral-embed")
BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))
VECTOR_DIM = 1024  # mistral-embed'in sabit çıktı boyutu

# Dosya yolları
_CHUNKS_FILE = Path(__file__).parent.parent / "ingestion" / "chunks.json"
_EMBEDDINGS_FILE = Path(__file__).parent.parent / "ingestion" / "data" / "embeddings.npy"

# -----------------------------------------------------------------------

_client: Mistral | None = None


def _get_client() -> Mistral:
    global _client
    if _client is None:
        api_key = os.getenv("MISTRAL_API_KEY", "")
        if not api_key or api_key == "your_api_key_here":
            raise EnvironmentError(
                "MISTRAL_API_KEY .env dosyasında tanımlı değil veya hâlâ placeholder. "
                "Gerçek anahtarınızı ekleyin: https://console.mistral.ai"
            )
        _client = Mistral(api_key=api_key)
    return _client


def embedding_dim() -> int:
    """Seçili modelin vektör boyutunu döndür (Qdrant koleksiyonu için gerekli)."""
    return VECTOR_DIM


def _embed_batch(texts: list[str]) -> np.ndarray:
    client = _get_client()
    response = client.embeddings.create(model=MODEL_NAME, inputs=texts)
    vectors = [item.embedding for item in response.data]
    return np.array(vectors, dtype=np.float32)


def embed_passages(texts: list[str]) -> np.ndarray:
    """
    Belge/chunk metinleri için embedding üret, BATCH_SIZE'lık gruplar hâlinde
    Mistral API'ye gönderir.

    Dönüş: shape (N, dim) float32 numpy dizisi
    """
    all_vectors = []
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        all_vectors.append(_embed_batch(batch))
        log.info("Embedding: %d / %d", min(i + BATCH_SIZE, len(texts)), len(texts))
    return np.concatenate(all_vectors, axis=0)


def embed_query(text: str) -> list[float]:
    """
    Tek bir arama sorgusu için embedding üret.
    Dönüş: Python list[float] (Qdrant client'ın beklediği format)
    """
    return _embed_batch([text])[0].tolist()


# --- Standalone: chunks.json → embeddings.npy -------------------------

def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    if not _CHUNKS_FILE.exists():
        log.error("chunks.json bulunamadı: %s", _CHUNKS_FILE)
        log.error("Önce 'python ingestion/chunk.py' çalıştır.")
        return

    chunks = json.loads(_CHUNKS_FILE.read_text(encoding="utf-8"))
    texts = [c["text"] for c in chunks]

    log.info("%d chunk için embedding üretiliyor (model: %s)...", len(texts), MODEL_NAME)

    embeddings = embed_passages(texts)  # (N, dim) float32

    _EMBEDDINGS_FILE.parent.mkdir(exist_ok=True)
    np.save(_EMBEDDINGS_FILE, embeddings)

    log.info("Kaydedildi: %s", _EMBEDDINGS_FILE)
    log.info("Shape: %s  |  dtype: %s", embeddings.shape, embeddings.dtype)
    log.info(
        "Örnek vektör (ilk 5 değer): %s",
        embeddings[0, :5].round(4),
    )


if __name__ == "__main__":
    main()
