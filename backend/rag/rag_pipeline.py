"""
rag_pipeline.py — Uçtan uca RAG akışı

Dışarıya açık arayüz:
    from rag.rag_pipeline import ask, RagResponse

Akış: soru → retrieve → build_prompt → generate → RagResponse

Config (.env'den):
    RETRIEVAL_TOP_K  (varsayılan: 5) — retrieve.py üzerinden
    MISTRAL_MODEL    (varsayılan: mistral-small-latest) — generate.py üzerinden
"""

import re
from dataclasses import dataclass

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
    sources: list[Source]          # yalnızca modelin atıf yaptığı kaynaklar
    retrieved: list[SearchResult]  # ham retrieval sonuçları (debug / eval için)


def _cited_sources(answer: str, chunks: list[SearchResult]) -> list[Source]:
    """
    Modelin cevabında geçen [N] atıf numaralarını parse eder ve yalnızca
    atıf yapılan chunk'ların tekrarsız kaynaklarını döndürür.

    Prompt'ta chunk'lar 1-tabanlı numaralandırılır ([1], [2], …).
    Model atıf yapmadıysa (ör. "bilgim yok" yanıtı) boş liste döner —
    bu kasıtlıdır: kullanılmayan kaynakları göstermek yanıltıcı olur.
    """
    cited_indices: set[int] = {int(m) for m in re.findall(r"\[(\d+)\]", answer)}
    if not cited_indices:
        return []

    seen: set[str] = set()
    sources: list[Source] = []
    for i, chunk in enumerate(chunks, 1):
        if i in cited_indices and chunk.source_url not in seen:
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
        sources=_cited_sources(answer, chunks),
        retrieved=chunks,
    )
