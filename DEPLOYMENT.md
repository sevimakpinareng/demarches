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

## 2. Cohere

Set `COHERE_API_KEY` on `demarches-api` — get a free trial key (no credit card
required) at https://dashboard.cohere.com/api-keys. This is the only secret that
must be filled in manually — everything else is already set.

It's used for two things: the RAG answer generation (`rag/generate.py`, model
`command-a-plus-05-2026`) and embeddings (`rag/embed.py`, model `embed-v5.0-pro`,
1024-dim). Trial keys are limited to 1,000 API calls/month, 20 chat req/min, 2,000
embed inputs/min — comfortably enough for this project's traffic.

**History:** embeddings originally ran locally via `sentence-transformers` + PyTorch,
but that alone exceeded the free plan's 512 MB RAM and OOM-killed the instance on
every startup. Switched to calling an API instead:
1. **Mistral** — its embeddings API removed the OOM problem, but Mistral requires a
   payment method on file for *any* API usage, even at near-zero volume.
2. **Google Gemini** — free tier needs no card, but new Google AI Studio projects are
   currently minting `AQ.`-prefixed API keys that the Generative Language API itself
   rejects with `401 ACCESS_TOKEN_TYPE_UNSUPPORTED` — a known, unresolved bug on
   Google's side (see discuss.ai.google.dev), not something fixable from this repo.
3. **Cohere** — free trial key, no card, works reliably. Both generation and
   embeddings now use it.

Because the embedding model/dimension has changed across these three providers,
`rag/index.py`'s `ensure_collection()` checks the live Qdrant collection's vector
size against the code's current `VECTOR_DIM` and recreates the collection if they
don't match (safe since there's no persistent disk anyway — see above).

## 3. Frontend CORS

Set `ALLOWED_ORIGINS` on `demarches-api` to the deployed frontend's origin(s),
comma-separated, e.g. `https://demarches.vercel.app,http://localhost:3000`. Without
this the browser blocks every request from the deployed frontend with a CORS error,
even though the API itself is healthy.

## 4. Redeploying

Both services have `autoDeploy: yes` on `main` — a push redeploys automatically. No
manual Blueprint sync needed for ordinary changes.
