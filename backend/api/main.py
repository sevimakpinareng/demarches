import json
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from rag.bootstrap import ensure_indexed_in_background
from rag.rag_pipeline import RagResponse, ask, ask_stream

app = FastAPI(
    title="Démarches API",
    description="Fransa'daki idari işlemler için RAG tabanlı asistan",
    version="0.2.0",
)

# ALLOWED_ORIGINS: virgülle ayrılmış liste (örn. Render/Vercel'de ayarlanır).
# .env'de/ortam değişkeninde yoksa sadece yerel geliştirme origin'ine izin verilir.
_allowed_origins = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_methods=["POST", "GET"],
    allow_headers=["Content-Type"],
)


@app.on_event("startup")
def _bootstrap_index() -> None:
    # Qdrant koleksiyonu boşsa (taze/yeniden başlamış container) arka planda
    # doldurur; /health bunu beklemeden hemen yanıt verir.
    ensure_indexed_in_background()


# --- Şemalar ---------------------------------------------------------------

class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)


class SourceOut(BaseModel):
    title: str
    url: str


class RetrievedChunkOut(BaseModel):
    chunk_id: str
    text: str
    source_url: str
    title: str
    category: str
    score: float


class AskResponse(BaseModel):
    answer: str
    sources: list[SourceOut]
    retrieved: list[RetrievedChunkOut]


# --- Endpoint'ler ----------------------------------------------------------

@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask_endpoint(body: AskRequest):
    """
    Kullanıcının sorusunu RAG pipeline'ından geçirir.

    - Qdrant'tan en alakalı top_k chunk'ı getirir.
    - Mistral'a kaynağa-sadık prompt gönderir.
    - Cevap + tekrarsız kaynak listesi + ham retrieval sonuçları döndürür.
    """
    try:
        result: RagResponse = ask(body.question, top_k=body.top_k)
    except EnvironmentError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    return AskResponse(
        answer=result.answer,
        sources=[SourceOut(title=s.title, url=s.url) for s in result.sources],
        retrieved=[
            RetrievedChunkOut(
                chunk_id=r.chunk_id,
                text=r.text,
                source_url=r.source_url,
                title=r.title,
                category=r.category,
                score=r.score,
            )
            for r in result.retrieved
        ],
    )


@app.post("/ask/stream")
def ask_stream_endpoint(body: AskRequest):
    """
    Kullanıcının sorusunu SSE (Server-Sent Events) ile streaming olarak yanıtlar.

    Event tipleri:
        {"type": "token",  "content": "..."}          — metin parçası
        {"type": "done",   "sources": [...], "retrieved": [...]}  — akış sonu
        {"type": "error",  "detail":  "..."}           — hata
    """
    def event_generator():
        try:
            for item in ask_stream(body.question, top_k=body.top_k):
                if isinstance(item, str):
                    payload = json.dumps({"type": "token", "content": item}, ensure_ascii=False)
                elif isinstance(item, RagResponse):
                    payload = json.dumps(
                        {
                            "type": "done",
                            "sources": [{"title": s.title, "url": s.url} for s in item.sources],
                            "retrieved": [
                                {
                                    "chunk_id": r.chunk_id,
                                    "text": r.text,
                                    "source_url": r.source_url,
                                    "title": r.title,
                                    "category": r.category,
                                    "score": r.score,
                                }
                                for r in item.retrieved
                            ],
                        },
                        ensure_ascii=False,
                    )
                else:
                    continue
                yield f"data: {payload}\n\n"

        except (EnvironmentError, ConnectionError) as exc:
            payload = json.dumps({"type": "error", "detail": str(exc)}, ensure_ascii=False)
            yield f"data: {payload}\n\n"
        except RuntimeError as exc:
            payload = json.dumps({"type": "error", "detail": str(exc)}, ensure_ascii=False)
            yield f"data: {payload}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
