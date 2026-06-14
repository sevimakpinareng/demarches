"""
rag_pipeline.py — Uçtan uca RAG akışı

Dışarıya açık arayüz:
    from rag.rag_pipeline import ask, RagResponse

Akış: soru → retrieve → build_prompt → generate → RagResponse

Config (.env'den):
    RETRIEVAL_TOP_K  (varsayılan: 5) — retrieve.py üzerinden
    MISTRAL_MODEL    (varsayılan: mistral-small-latest) — generate.py üzerinden
"""

from dataclasses import dataclass, field

from rag.generate import generate
from rag.prompt import build_prompt
from rag.retrieve import SearchResult, retrieve


@dataclass
class Source:
    title: str
    url: str


@dataclass
class RagResponse:
    answer: str
    sources: list[Source]        # tekrarsız (başlık+URL) kaynak listesi
    retrieved: list[SearchResult]  # ham retrieval sonuçları (debug için)


def _deduplicate_sources(chunks: list[SearchResult]) -> list[Source]:
    """
    Chunk listesinden tekrarsız kaynak listesi çıkar.
    Aynı URL birden fazla chunk'ta geçebilir; her URL bir kez listelenir.
    Sıra: retrieval skoruna göre (en alakalı önce).
    """
    seen: set[str] = set()
    sources: list[Source] = []
    for chunk in chunks:
        if chunk.source_url not in seen:
            seen.add(chunk.source_url)
            sources.append(Source(title=chunk.title, url=chunk.source_url))
    return sources


def ask(question: str, top_k: int | None = None) -> RagResponse:
    """
    Kullanıcının sorusunu uçtan uca RAG pipeline'ından geçirir.

    Args:
        question: Kullanıcının doğal dil sorusu.
        top_k:    Kaç chunk alınacak; None → retrieve.py varsayılanı (.env).

    Returns:
        RagResponse(answer, sources, retrieved)

    Raises:
        RuntimeError: Mistral API hatası veya bağlantı sorunu.
    """
    kwargs = {"top_k": top_k} if top_k is not None else {}
    chunks = retrieve(question, **kwargs)

    system_prompt, user_prompt = build_prompt(question, chunks)
    answer = generate(user_prompt, system_prompt=system_prompt)

    return RagResponse(
        answer=answer,
        sources=_deduplicate_sources(chunks),
        retrieved=chunks,
    )
