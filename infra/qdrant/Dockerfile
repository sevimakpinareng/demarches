# Self-hosted Qdrant for Render (no Qdrant Cloud account needed).
#
# NOTE: Render's free plan has no persistent disk, so this container's data
# does not survive a redeploy or restart. backend/rag/bootstrap.py detects an
# empty collection on API startup and re-indexes automatically from
# backend/ingestion/chunks.json, so the service is self-healing — just slower
# to answer questions for the first minute or two after any restart.
FROM qdrant/qdrant:v1.12.4

# Render's Docker runtime routes traffic to this exposed port.
EXPOSE 6333

# QDRANT__SERVICE__API_KEY is supplied as a Render environment variable at
# runtime (not baked in here), so Qdrant enforces it automatically.
