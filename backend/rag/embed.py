"""
embed.py — Metin → embedding vektörü dönüşümü (Google Gemini embeddings API)

Modül olarak kullanım (index.py ve retrieve.py tarafından import edilir):
    from rag.embed import embed_passages, embed_query, embedding_dim

Standalone kullanım (chunks.json → embeddings.npy):
    python -m rag.embed

Config (.env'den):
    GEMINI_API_KEY         (zorunlu — generate.py ile aynı anahtar)
    EMBEDDING_MODEL        Gemini embedding modeli (varsayılan: gemini-embedding-001)
    EMBEDDING_BATCH_SIZE   Batch boyutu (varsayılan: 32)

NOT: Bu modül önce yerel `sentence-transformers` (+ PyTorch), sonra Mistral'in
embeddings API'sini kullandı. Mistral'in API tarafı ücretsiz değil (kart/ödeme
yöntemi şartı var); Gemini'nin ücretsiz katmanı (Google AI Studio anahtarıyla)
kart gerektirmeden kullanılabiliyor, bu yüzden geçiş yapıldı.

gemini-embedding-001, 3072 boyutun dışındaki çıktılar için manuel L2
normalizasyonu gerektirir (Google'ın kendi dokümantasyonunda belirtilen bir
gereklilik) — bu modül bunu otomatik yapar.
"""

import json
import logging
import os
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(Path(__file__).parent.parent.parent / ".env")

log = logging.getLogger(__name__)

# --- Config ------------------------------------------------------------

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "gemini-embedding-001")
BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))
VECTOR_DIM = 768  # Google'ın önerdiği boyutlardan biri (128-3072 arası seçilebilir)

# Dosya yolları
_CHUNKS_FILE = Path(__file__).parent.parent / "ingestion" / "chunks.json"
_EMBEDDINGS_FILE = Path(__file__).parent.parent / "ingestion" / "data" / "embeddings.npy"

# -----------------------------------------------------------------------

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        api_key = os.getenv("GEMINI_API_KEY", "")
        if not api_key or api_key == "your_api_key_here":
            raise EnvironmentError(
                "GEMINI_API_KEY .env dosyasında tanımlı değil veya hâlâ placeholder. "
                "Ücretsiz bir anahtar alın (kredi kartı gerekmez): "
                "https://aistudio.google.com/apikey"
            )
        _client = genai.Client(api_key=api_key)
    return _client


def embedding_dim() -> int:
    """Seçili modelin vektör boyutunu döndür (Qdrant koleksiyonu için gerekli)."""
    return VECTOR_DIM


def _normalize(vectors: np.ndarray) -> np.ndarray:
    """
    gemini-embedding-001, VECTOR_DIM != 3072 olduğunda normalize edilmemiş
    vektör döndürür — Google'ın dokümantasyonu bu durumda manuel L2
    normalizasyonu şart koşuyor (aksi halde kosinüs benzerliği bozulur).
    """
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0  # sıfıra bölmeyi önle
    return vectors / norms


def _embed_batch(texts: list[str], task_type: str) -> np.ndarray:
    client = _get_client()
    response = client.models.embed_content(
        model=MODEL_NAME,
        contents=texts,
        config=types.EmbedContentConfig(
            task_type=task_type,
            output_dimensionality=VECTOR_DIM,
        ),
    )
    vectors = np.array([item.values for item in response.embeddings], dtype=np.float32)
    return _normalize(vectors)


def embed_passages(texts: list[str]) -> np.ndarray:
    """
    Belge/chunk metinleri için embedding üret, BATCH_SIZE'lık gruplar hâlinde
    Gemini API'ye gönderir.

    Dönüş: shape (N, dim) float32 numpy dizisi
    """
    all_vectors = []
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        all_vectors.append(_embed_batch(batch, task_type="RETRIEVAL_DOCUMENT"))
        log.info("Embedding: %d / %d", min(i + BATCH_SIZE, len(texts)), len(texts))
    return np.concatenate(all_vectors, axis=0)


def embed_query(text: str) -> list[float]:
    """
    Tek bir arama sorgusu için embedding üret.
    Dönüş: Python list[float] (Qdrant client'ın beklediği format)
    """
    return _embed_batch([text], task_type="RETRIEVAL_QUERY")[0].tolist()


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
