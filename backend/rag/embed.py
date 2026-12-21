"""
embed.py — Metin → embedding vektörü dönüşümü (Cohere embeddings API)

Modül olarak kullanım (index.py ve retrieve.py tarafından import edilir):
    from rag.embed import embed_passages, embed_query, embedding_dim

Standalone kullanım (chunks.json → embeddings.npy):
    python -m rag.embed

Config (.env'den):
    COHERE_API_KEY         (zorunlu — generate.py ile aynı anahtar)
    EMBEDDING_MODEL        Cohere embedding modeli (varsayılan: embed-v5.0-pro)
    EMBEDDING_BATCH_SIZE   Batch boyutu (varsayılan: 32, Cohere limiti: 96)

NOT: Bu modül sırasıyla yerel `sentence-transformers` (+ PyTorch), Mistral
embeddings API, ve Google Gemini embeddings API kullandı. Mistral'in API
kullanımı kart/ödeme yöntemi gerektiriyor; Gemini'nin yeni "AQ." formatındaki
API anahtarları Google'ın kendi tarafında bilinen bir bug nedeniyle
401 ACCESS_TOKEN_TYPE_UNSUPPORTED hatası veriyor (çözülmemiş bir platform
sorunu). Cohere'in ücretsiz deneme anahtarı (kart gerekmez, ayda 1000 istek)
güvenilir şekilde çalıştığı için son olarak ona geçildi.
"""

import json
import logging
import os
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
import cohere

load_dotenv(Path(__file__).parent.parent.parent / ".env")

log = logging.getLogger(__name__)

# --- Config ------------------------------------------------------------

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "embed-v5.0-pro")
BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))  # Cohere limiti: istek başına 96 metin
VECTOR_DIM = 1024  # output_dimension olarak seçildi (2048/1536/1024/768/512/256 arasından)

# Dosya yolları
_CHUNKS_FILE = Path(__file__).parent.parent / "ingestion" / "chunks.json"
_EMBEDDINGS_FILE = Path(__file__).parent.parent / "ingestion" / "data" / "embeddings.npy"

# -----------------------------------------------------------------------

_client: cohere.ClientV2 | None = None


def _get_client() -> cohere.ClientV2:
    global _client
    if _client is None:
        api_key = os.getenv("COHERE_API_KEY", "")
        if not api_key or api_key == "your_api_key_here":
            raise EnvironmentError(
                "COHERE_API_KEY .env dosyasında tanımlı değil veya hâlâ placeholder. "
                "Ücretsiz bir anahtar alın (kredi kartı gerekmez): "
                "https://dashboard.cohere.com/api-keys"
            )
        _client = cohere.ClientV2(api_key=api_key)
    return _client


def embedding_dim() -> int:
    """Seçili modelin vektör boyutunu döndür (Qdrant koleksiyonu için gerekli)."""
    return VECTOR_DIM


def _embed_batch(texts: list[str], input_type: str) -> np.ndarray:
    client = _get_client()
    response = client.embed(
        model=MODEL_NAME,
        input_type=input_type,
        texts=texts,
        embedding_types=["float"],
        output_dimension=VECTOR_DIM,
    )
    return np.array(response.embeddings.float_, dtype=np.float32)


def embed_passages(texts: list[str]) -> np.ndarray:
    """
    Belge/chunk metinleri için embedding üret, BATCH_SIZE'lık gruplar hâlinde
    Cohere API'ye gönderir (input_type=search_document).

    Dönüş: shape (N, dim) float32 numpy dizisi
    """
    all_vectors = []
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        all_vectors.append(_embed_batch(batch, input_type="search_document"))
        log.info("Embedding: %d / %d", min(i + BATCH_SIZE, len(texts)), len(texts))
    return np.concatenate(all_vectors, axis=0)


def embed_query(text: str) -> list[float]:
    """
    Tek bir arama sorgusu için embedding üret (input_type=search_query).
    Dönüş: Python list[float] (Qdrant client'ın beklediği format)
    """
    return _embed_batch([text], input_type="search_query")[0].tolist()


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
