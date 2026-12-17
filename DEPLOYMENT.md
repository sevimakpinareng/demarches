# Deployment (Render)

## 1. Qdrant (vector DB)

Local dev uses the `docker-compose.yml` Qdrant container, which isn't reachable from
Render. For production, create a free cluster at
[cloud.qdrant.io](https://cloud.qdrant.io) and set, in the Render dashboard
(Environment tab — do not commit these):

| Env var | Value |
|---|---|
| `QDRANT_URL` | e.g. `https://xxxxx.cloud.qdrant.io:6333` |
| `QDRANT_API_KEY` | the cluster's API key |

Then re-run the indexing pipeline once against the new cluster so it has data:

```bash
cd backend
QDRANT_URL=... QDRANT_API_KEY=... python -m rag.index
```

## 2. Mistral

Set `MISTRAL_API_KEY` in the Render dashboard.

## 3. Frontend CORS

Set `ALLOWED_ORIGINS` to the deployed frontend's origin(s), comma-separated, e.g.
`https://demarches.vercel.app,http://localhost:3000`. Without this the browser blocks
every request from the deployed frontend with a CORS error, even though the API itself
is healthy.

## 4. Apply the Blueprint

Render dashboard → **New → Blueprint** → pick this repo → Apply. It reads
`render.yaml` and builds `backend/Dockerfile`.

## 5. Known constraint: free-tier RAM and the embedding model

`EMBEDDING_MODEL` (`intfloat/multilingual-e5-base`) loads **lazily on the first
`/ask` request**, not at startup — so `/health` will report healthy even if the first
real question then crashes the instance. Render's free web service plan has **512 MB
RAM**; `sentence-transformers` + its PyTorch dependency alone typically use several
hundred MB once the model is loaded, which leaves little headroom for the rest of the
app and can get the process OOM-killed under real traffic (the instance will restart
in a loop, and `/ask` will intermittently return 502/503).

Two ways to remove this risk, in order of effort:

- **Upgrade the Render plan** (e.g. Starter, 512 MB → more) for this service. No code
  change — the quickest fix if the project just needs to stay up for a demo/interview.
- **Swap local embeddings for an API-based embedding model** (e.g. Mistral's own
  `embed` endpoint instead of `sentence-transformers`) so the service never loads a
  model into its own memory. This removes `sentence-transformers`/`torch` from
  `requirements.txt` entirely, which also makes the Docker image much smaller and the
  cold start much faster — but it's a real architecture change (re-embed the existing
  corpus with the new model, update `rag/embed.py`), not a one-line fix, so it's worth
  doing deliberately rather than as part of this patch.
