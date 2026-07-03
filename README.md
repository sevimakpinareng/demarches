# Démarches — Source-faithful RAG assistant for French administrative procedures

🇬🇧 English | 🇹🇷 [Türkçe](README.tr.md)

[![CI](https://github.com/sevimakpinareng/demarches/actions/workflows/ci.yml/badge.svg)](https://github.com/sevimakpinareng/demarches/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Helps people arriving in France quickly access accurate, source-grounded answers about
bureaucratic processes such as sécurité sociale, carte Vitale, CAF, and titre de séjour.

![Démarches demo](assets/demo.gif)

---

## Why this project?

Administrative procedures in France are fragmented, contradictory, and usually require
French fluency to navigate. Existing AI tools try to fill this gap but frequently
hallucinate. What makes this assistant different: **when it doesn't know, it honestly
says "I have no official source for that"**. Every answer is grounded exclusively in
official documents from service-public.fr and ameli.fr; if a question falls outside the
corpus, it returns no sources rather than inventing them.

---

## Features

- **Official-source answers** — corpus built from service-public.fr, ameli.fr, and
  related government documents
- **Inline citation display** — the model cites sources with `[N]` markers in its
  answer; only cited sources are returned, never uncited ones
- **Refuses to hallucinate** — for out-of-corpus questions the model explicitly says
  "no official source available" instead of guessing (`refusal_rate: 100%`)
- **Multilingual retrieval** — multilingual-e5-base retrieves correct chunks from the
  same corpus for both French and Turkish queries
- **FR / EN interface** — language toggle for UI labels; answer language follows the
  question language (determined on the backend)
- **Automated evaluation** — retrieval and faithfulness eval pipeline included

---

## Evaluation Results

Results from a real Mistral run (2026-06-15):

| Metric | Value | Description |
|--------|------:|-------------|
| hit\_rate@5 | **100.0%** | Correct chunk in top-5 for all 17 questions |
| top1\_accuracy | **94.1%** | Closest chunk is the correct source |
| grounded\_rate | **76.5%** | Answers contain `[N]` citation + non-empty sources |
| refusal\_rate | **100.0%** | All 3 out-of-corpus questions correctly refused |
| overall\_faithfulness | **80.0%** | Combined grounded + refused rate |

> **Note:** `grounded_rate` is a **proxy metric** — it measures whether the model uses
> the `[N]` citation format, not whether the content is factually accurate. True
> hallucination detection requires human evaluation or an LLM-as-judge approach. This
> score is a fast indicator of behavioral consistency.

---

## Architecture

A user query flows through the Next.js chat UI → FastAPI (`/ask/stream`) → Qdrant vector search (top-k=5) → Mistral LLM generation, with the model citing only retrieved official sources inline.

```
User question
      │
      ▼
  Embedding          intfloat/multilingual-e5-base (768 dims)
      │
      ▼
Qdrant retrieval     cosine similarity, top-k=5 chunks
      │
      ▼
Source-faithful prompt  system + user message; refusal instruction if no source
      │
      ▼
  Mistral API        mistral-small-latest
      │
      ▼
/ask response        { answer, sources, retrieved }
      │
      ▼
Next.js frontend     answer bubble + source cards (or refusal notice)
```

**Faithfulness mechanism:** The prompt constrains the model to rely only on retrieved
chunks and cite them inline with `[N]`. Uncited sources are never included in the
response. For out-of-corpus questions the model makes no citations → `sources: []` →
the frontend shows an amber refusal notice.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python · FastAPI · Uvicorn |
| Vector DB | Qdrant |
| LLM | Mistral AI (`mistral-small-latest`) |
| Embedding | `intfloat/multilingual-e5-base` (sentence-transformers) |
| Frontend | Next.js 16 · TypeScript · Tailwind CSS |
| Infrastructure | Docker Compose (Qdrant + PostgreSQL) |
| Testing | pytest |

---

## Project Structure

```
Démarches/
├── backend/
│   ├── api/          FastAPI endpoints (/ask, /health)
│   ├── ingestion/    Document fetching, chunking, corpus JSON
│   ├── rag/          embed · retrieve · generate · prompt · pipeline
│   ├── eval/         Retrieval and faithfulness evaluation scripts
│   └── tests/        pytest test suite
├── frontend/         Next.js 16 chat interface
└── docker-compose.yml
```

---

## Setup

All three services — **Qdrant + backend + frontend** — must be running simultaneously.

### 1. Environment Variables

```bash
cp .env.example .env
# Add your MISTRAL_API_KEY
```

### 2. Python Environment

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Docker Services (Qdrant + PostgreSQL)

```bash
docker compose up -d
```

### 4. Vector Index

On first run, embeddings must be loaded into Qdrant:

```bash
# Inside backend/, with venv active:
python -m rag.index
# → "Done. Total points in Qdrant: 152"
```

### 5. Backend

```bash
# Inside backend/:
uvicorn api.main:app --port 8001
```

Verify: `curl http://localhost:8001/health` → `{"status":"ok"}`

### 6. Frontend

```bash
cd frontend
cp .env.example .env.local   # NEXT_PUBLIC_API_URL=http://localhost:8001
npm install
npm run dev
# → http://localhost:3000
```

---

## License

MIT © 2026 Sevim Akpınar
