"""
retrieve.py — Qdrant'tan semantik arama

Modül olarak kullanım (gelecekte API katmanı tarafından import edilir):
    from rag.retrieve import retrieve

Standalone kullanım:
    python -m rag.retrieve "öğrenci olarak sağlık sigortasına nasıl kaydolurum?"

Config (.env'den):
    QDRANT_HOST        (varsayılan: localhost)
    QDRANT_PORT        (varsayılan: 6333)
    QDRANT_COLLECTION  (varsayılan: demarches)
    RETRIEVAL_TOP_K    (varsayılan: 5)
"""

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent.parent / ".env")

from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse

from rag.embed import embed_query
from rag.index import COLLECTION, get_client

# --- Config ----------------------------------------------------------------

TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "5"))

# ---------------------------------------------------------------------------


@dataclass
class SearchResult:
    chunk_id:   str
    text:       str
    source_url: str
    title:      str
    name:       str
    category:   str
    heading:    str
    score:      float


def retrieve(query: str, top_k: int = TOP_K) -> list[SearchResult]:
    """
    Soruyu embed et, Qdrant'ta ara, üst top_k sonucu döndür.

    Args:
        query:  Kullanıcının doğal dil sorusu.
        top_k:  Kaç sonuç isteniyor (varsayılan .env'den).

    Returns:
        Benzerlik skoruna göre azalan sıralı SearchResult listesi.
    """
    vector = embed_query(query)
    client = get_client()

    try:
        hits = client.query_points(
            collection_name=COLLECTION,
            query=vector,
            limit=top_k,
            with_payload=True,
        ).points
    except (ResponseHandlingException, UnexpectedResponse) as exc:
        raise ConnectionError(
            "Vektör veritabanına ulaşılamıyor. "
            "Servis şu an kullanılamıyor, lütfen daha sonra tekrar deneyin."
        ) from exc

    results = []
    for hit in hits:
        p = hit.payload or {}
        results.append(
            SearchResult(
                chunk_id=p.get("chunk_id", ""),
                text=p.get("text", ""),
                source_url=p.get("source_url", ""),
                title=p.get("title", ""),
                name=p.get("name", ""),
                category=p.get("category", ""),
                heading=p.get("heading", ""),
                score=hit.score,
            )
        )
    return results


# --- Standalone: komut satırından sorgu -----------------------------------

def _print_results(query: str, results: list[SearchResult]) -> None:
    print(f"\nSoru: {query}")
    print("=" * 72)
    for i, r in enumerate(results, 1):
        preview = r.text[:200].replace("\n", " ")
        print(f"\n[{i}] skor={r.score:.4f}  kategori={r.category}")
        print(f"    başlık : {r.title}")
        print(f"    kaynak : {r.source_url}")
        print(f"    metin  : {preview}...")
    print()


def main() -> None:
    if len(sys.argv) < 2:
        print("Kullanım: python -m rag.retrieve '<soru>'")
        sys.exit(1)

    query = " ".join(sys.argv[1:])
    results = retrieve(query)
    _print_results(query, results)


if __name__ == "__main__":
    main()
