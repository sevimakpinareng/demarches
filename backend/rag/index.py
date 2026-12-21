"""
index.py — chunks.json + embeddings.npy → Qdrant koleksiyonu

Standalone kullanım:
    python -m rag.index

Config (.env'den):
    QDRANT_HOST            (varsayılan: localhost)
    QDRANT_PORT            (varsayılan: 6333)
    QDRANT_COLLECTION      (varsayılan: demarches)
    EMBEDDING_MODEL        embed.py ile aynı değer olmalı

ID stratejisi: Her chunk'ın chunk_id alanından uuid5 ile deterministik UUID
üretilir. Script tekrar çalıştırıldığında aynı UUID upsert edilir → nokta
kopyalanmaz, mevcut veriler korunur.
"""

import json
import logging
import os
import uuid
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

load_dotenv(Path(__file__).parent.parent.parent / ".env")

log = logging.getLogger(__name__)

# --- Config ----------------------------------------------------------------

# Qdrant Cloud (production): tek bir https:// URL + API key kullanır.
# Yerel Qdrant (docker-compose): host/port ile çalışır, QDRANT_URL boşsa devreye girer.
QDRANT_URL     = os.getenv("QDRANT_URL", "")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "")
QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT = int(os.getenv("QDRANT_PORT", "6333"))
COLLECTION  = os.getenv("QDRANT_COLLECTION", "demarches")
VECTOR_DIM  = 1024         # embed.py ile aynı değer olmalı (embed.py'deki VECTOR_DIM)
BATCH_SIZE  = 64           # Qdrant'a kaç nokta bir seferde gönderilsin

# Chunk ID → UUID dönüşümü için sabit namespace
_NS = uuid.UUID("12345678-1234-5678-1234-567812345678")

_CHUNKS_FILE     = Path(__file__).parent.parent / "ingestion" / "chunks.json"
_EMBEDDINGS_FILE = Path(__file__).parent.parent / "ingestion" / "data" / "embeddings.npy"

# ---------------------------------------------------------------------------


def chunk_uuid(chunk_id: str) -> str:
    """chunk_id → deterministik UUID string."""
    return str(uuid.uuid5(_NS, chunk_id))


def get_client() -> QdrantClient:
    # QDRANT_URL set edilmişse (Qdrant Cloud veya Render'da kendi barındırdığımız
    # public https URL) API key ile bağlanır; değilse yerel host:port'a düşer.
    #
    # port=None önemli: qdrant-client'ın varsayılanı, URL'de port yoksa 6333'tür
    # (Qdrant'ın kendi iç portu) — ama Render'ın public https ucu 443'te. port=None
    # vermek, qdrant-client'a scheme'in kendi varsayılan portunu kullanmasını
    # söyler (https → 443, http → 80).
    if QDRANT_URL:
        return QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY or None, port=None)
    return QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)


def ensure_collection(client: QdrantClient) -> None:
    """
    Koleksiyon yoksa oluştur. Varsa ama vektör boyutu (VECTOR_DIM) uyuşmuyorsa
    (örn. embedding sağlayıcısı/modeli değiştiği için) koleksiyonu silip doğru
    boyutla yeniden oluştur — zaten kalıcı disk olmadığından veri geçici.
    """
    existing = {c.name for c in client.get_collections().collections}
    if COLLECTION not in existing:
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(size=VECTOR_DIM, distance=Distance.COSINE),
        )
        log.info("Koleksiyon oluşturuldu: %s (dim=%d, cosine)", COLLECTION, VECTOR_DIM)
        return

    info = client.get_collection(COLLECTION)
    current_dim = info.config.params.vectors.size
    if current_dim != VECTOR_DIM:
        log.warning(
            "Koleksiyon %s yanlış boyutta (mevcut=%d, beklenen=%d) — "
            "muhtemelen embedding modeli değişti. Yeniden oluşturuluyor.",
            COLLECTION, current_dim, VECTOR_DIM,
        )
        client.delete_collection(COLLECTION)
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(size=VECTOR_DIM, distance=Distance.COSINE),
        )
        log.info("Koleksiyon yeniden oluşturuldu: %s (dim=%d, cosine)", COLLECTION, VECTOR_DIM)
    else:
        log.info("Koleksiyon zaten mevcut: %s (dim=%d)", COLLECTION, current_dim)


def build_points(chunks: list[dict], embeddings: np.ndarray) -> list[PointStruct]:
    """Her chunk için Qdrant PointStruct oluştur."""
    points = []
    for chunk, vec in zip(chunks, embeddings):
        points.append(
            PointStruct(
                id=chunk_uuid(chunk["chunk_id"]),
                vector=vec.tolist(),
                payload={
                    "chunk_id":   chunk["chunk_id"],
                    "text":       chunk["text"],
                    "source_url": chunk.get("source_url", ""),
                    "title":      chunk.get("title", ""),
                    "name":       chunk.get("name", ""),
                    "category":   chunk.get("category", ""),
                    "heading":    chunk.get("heading", ""),
                },
            )
        )
    return points


def upsert_batched(client: QdrantClient, points: list[PointStruct]) -> None:
    """Noktaları batch'ler halinde upsert et."""
    total = len(points)
    for i in range(0, total, BATCH_SIZE):
        batch = points[i : i + BATCH_SIZE]
        client.upsert(collection_name=COLLECTION, points=batch)
        log.info("Upsert: %d / %d", min(i + BATCH_SIZE, total), total)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    if not _CHUNKS_FILE.exists():
        log.error("chunks.json bulunamadı: %s", _CHUNKS_FILE)
        return
    if not _EMBEDDINGS_FILE.exists():
        log.error("embeddings.npy bulunamadı: %s", _EMBEDDINGS_FILE)
        log.error("Önce 'python -m rag.embed' çalıştır.")
        return

    chunks: list[dict] = json.loads(_CHUNKS_FILE.read_text(encoding="utf-8"))
    embeddings: np.ndarray = np.load(_EMBEDDINGS_FILE)

    if len(chunks) != len(embeddings):
        log.error(
            "Chunk sayısı (%d) ile embedding sayısı (%d) uyuşmuyor.",
            len(chunks), len(embeddings),
        )
        return

    log.info("Yüklenecek: %d chunk, vektör boyutu: %d", len(chunks), embeddings.shape[1])

    client = get_client()
    ensure_collection(client)

    points = build_points(chunks, embeddings)
    upsert_batched(client, points)

    count = client.count(collection_name=COLLECTION).count
    log.info("Tamamlandı. Qdrant'taki toplam nokta sayısı: %d", count)


if __name__ == "__main__":
    main()
