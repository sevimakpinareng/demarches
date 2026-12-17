# Deployment (Render)

This repo is deployed as two Render web services, both free plan, Frankfurt:

- **demarches-qdrant** — the official `qdrant/qdrant` image, built from
  `infra/qdrant/Dockerfile`. No Qdrant Cloud account needed.
- **demarches-api** — the FastAPI backend, built from `backend/Dockerfile`.

## 1. Qdrant

Self-hosted on Render instead of Qdrant Cloud, to avoid requiring a card on file for a
free cluster. Protected by `QDRANT__SERVICE__API_KEY` (set directly on the
`demarches-qdrant` service). The API connects to it via:

| Env var (on `demarches-api`) | Value |
|---|---|
| `QDRANT_URL` | `http://demarches-qdrant:6333` — Render's internal service-to-service network, not public |
| `QDRANT_API_KEY` | same value as `demarches-qdrant`'s `QDRANT__SERVICE__API_KEY` |

**Trade-off:** Render's free plan has no persistent disk, so `demarches-qdrant`'s data
does not survive a restart or redeploy. `backend/rag/bootstrap.py` handles this: on
every API startup it checks the collection's point count in a background thread (so
`/health` isn't blocked) and automatically re-embeds + re-indexes `chunks.json` if the
collection is empty. The practical effect: for the first minute or so after either
service restarts, `/ask` returns a 503 ("servis şu an kullanılamıyor") until
re-indexing finishes, then it works normally. If this matters for a live demo, moving
`demarches-qdrant` to a paid Render plan with a persistent disk removes the trade-off
entirely (no code change needed).

## 2. Mistral

Set `MISTRAL_API_KEY` on `demarches-api` (console.mistral.ai). This is the only secret
that must be filled in manually — everything else is already set.

It's used for two things: the RAG answer generation (`rag/generate.py`), and now also
embeddings (`rag/embed.py`, model `mistral-embed`). Embeddings originally ran locally
via `sentence-transformers` + PyTorch, but that alone exceeded the free plan's 512 MB
RAM and OOM-killed the instance on every startup. Calling Mistral's embeddings API
instead removes that dependency entirely — smaller image, faster cold start, no more
OOM.

## 3. Frontend CORS

Set `ALLOWED_ORIGINS` on `demarches-api` to the deployed frontend's origin(s),
comma-separated, e.g. `https://demarches.vercel.app,http://localhost:3000`. Without
this the browser blocks every request from the deployed frontend with a CORS error,
even though the API itself is healthy.

## 4. Redeploying

Both services have `autoDeploy: yes` on `main` — a push redeploys automatically. No
manual Blueprint sync needed for ordinary changes.
