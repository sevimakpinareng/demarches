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
| `QDRANT_URL` | `https://demarches-qdrant.onrender.com` — the service's **public** URL |
| `QDRANT_API_KEY` | same value as `demarches-qdrant`'s `QDRANT__SERVICE__API_KEY` |

**Why the public URL and not the internal hostname:** Render's free-plan web services
can *send* private-network requests but can't *receive* them, so `demarches-qdrant`
(also free plan) isn't reachable at its internal hostname (`demarches-qdrant:6333`)
from another free service — confirmed via Render's own docs and live logs
(`Name or service not known`). The public HTTPS URL works instead. Relatedly,
`rag/index.py`'s `get_client()` passes `port=None` to `QdrantClient`, because the
library's default `port=6333` would otherwise override the URL's implied port (443)
and break the TLS connection to Render's edge.

**Trade-off:** Render's free plan has no persistent disk, so `demarches-qdrant`'s data
does not survive a restart or redeploy. `backend/rag/bootstrap.py` handles this: on
every API startup it checks the collection's point count in a background thread (so
`/health` isn't blocked) and automatically re-embeds + re-indexes `chunks.json` if the
collection is empty. The practical effect: for the first minute or so after either
service restarts, `/ask` returns a 503 ("servis şu an kullanılamıyor") until
re-indexing finishes, then it works normally. If this matters for a live demo, moving
`demarches-qdrant` to a paid Render plan with a persistent disk removes the trade-off
entirely (no code change needed).

## 2. Gemini

Set `GEMINI_API_KEY` on `demarches-api` — get a free key (no credit card required) at
https://aistudio.google.com/apikey. This is the only secret that must be filled in
manually — everything else is already set.

It's used for two things: the RAG answer generation (`rag/generate.py`, model
`gemini-3.8-flash`) and embeddings (`rag/embed.py`, model `gemini-embedding-001`,
768-dim, L2-normalized manually per Google's docs since the output isn't the full
3072-dim size).

**History:** embeddings originally ran locally via `sentence-transformers` + PyTorch,
but that alone exceeded the free plan's 512 MB RAM and OOM-killed the instance on
every startup. Switched to calling an API instead — first Mistral's embeddings API,
then both generation and embeddings were moved to Gemini, because Mistral's API usage
requires a payment method on file even at low volume, while Gemini's free tier works
with just an API key (1k requests/day, no card).

## 3. Frontend CORS

Set `ALLOWED_ORIGINS` on `demarches-api` to the deployed frontend's origin(s),
comma-separated, e.g. `https://demarches.vercel.app,http://localhost:3000`. Without
this the browser blocks every request from the deployed frontend with a CORS error,
even though the API itself is healthy.

## 4. Redeploying

Both services have `autoDeploy: yes` on `main` — a push redeploys automatically. No
manual Blueprint sync needed for ordinary changes.
