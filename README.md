# Démarches — Source-faithful RAG assistant for French administrative procedures

🇬🇧 English | 🇹🇷 [Türkçe](README.tr.md)

[![CI](https://github.com/sevimakpinareng/demarches/actions/workflows/ci.yml/badge.svg)](https://github.com/sevimakpinareng/demarches/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Helps people arriving in France quickly access accurate, source-grounded answers about
bureaucratic processes such as sécurité sociale, carte Vitale, CAF, and titre de séjour.
The interface is a full editorial product page — not just a chat widget — built around one
idea: **answer from official sources, or say so honestly when you can’t.**

🔗 **Live demo:** [demarches-frontend.onrender.com](https://demarches-frontend.onrender.com)

![Démarches demo — asking a question, streaming answer with cited sources, and the honest refusal state](assets/demo.gif)

---

## Design

A warm-but-official editorial identity: a paper-toned background, a navy accent drawn from
the French flag (without feeling corporate), a Fraunces serif display face for headings next
to Public Sans body text, and a restrained red accent reserved for the one moment it matters
— the refusal state. Full light/dark theming (system-aware + manual toggle), scroll-triggered
reveals via Framer Motion, and a hero/how-it-works/chat/footer structure instead of a bare
textbox.

| | |
|---|---|
| ![Hero section](assets/screenshot-hero.jpg) | ![Dark mode](assets/screenshot-dark.jpg) |
| Hero — editorial headline, FR/EN and theme toggles | Dark mode, toggled from the navbar |

![Honest refusal for an out-of-scope question](assets/screenshot-refusal.jpg)

*The feature this project is actually about: when no official source covers the question, the
UI says so plainly instead of generating a plausible-looking answer.*

Built accessibly, not just prettily: streaming/answer regions are `aria-live="polite"`, the
scanning state carries `role="status"`, every animation respects
`prefers-reduced-motion`, and color pairs were checked against WCAG AA contrast.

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
- **Multilingual retrieval** — Cohere's `embed-v5.0-pro` retrieves correct chunks from
  the same corpus for both French and Turkish queries
- **FR / EN interface** — language toggle for UI labels; answer language follows the
  question language (determined on the backend)
- **Automated evaluation** — retrieval and faithfulness eval pipeline included
- **Editorial, accessible UI** — hero + how-it-works + chat + footer page (not a bare
  widget), light/dark theming, Fraunces/Public Sans type system, WCAG AA-checked contrast,
  `prefers-reduced-motion`-aware animations

---

## Evaluation Results

Results from a real run (2026-06-15, on the original Mistral-based pipeline; the
retrieval/faithfulness mechanism is unchanged after the later move to Cohere, see
below):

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

A user query flows through the Next.js chat UI → FastAPI (`/ask/stream`) → Qdrant vector search (top-k=5) → Cohere LLM generation, with the model citing only retrieved official sources inline.

```
User question
      │
      ▼
  Embedding          Cohere embed-v5.0-pro (1024 dims)
      │
      ▼
Qdrant retrieval     cosine similarity, top-k=5 chunks
      │
      ▼
Source-faithful prompt  system + user message; refusal instruction if no source
      │
      ▼
  Cohere API         command-a-plus-05-2026
      │
      ▼
/ask response        { answer, sources, retrieved }
      │
      ▼
Next.js frontend     answer bubble + source cards (or refusal notice)
```

> **Note:** this project originally used Mistral for both embedding and generation,
> then briefly tried Google Gemini (abandoned due to a platform-side bug affecting
> newly-issued API keys), and now runs on Cohere's free-tier API (no credit card
> required) for both. See [DEPLOYMENT.md](DEPLOYMENT.md) for the full story.

**Faithfulness mechanism:** The prompt constrains the model to rely only on retrieved
chunks and cite them inline with `[N]`. Uncited sources are never included in the
response. For out-of-corpus questions the model makes no citations → `sources: []` →
the frontend shows an amber refusal notice.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python · FastAPI · Uvicorn |
| Vector DB | Qdrant (self-hosted, Docker on Render) |
| LLM | Cohere API (`command-a-plus-05-2026`) |
| Embedding | Cohere API (`embed-v5.0-pro`, 1024 dims) |
| Frontend | Next.js 16 · TypeScript · Tailwind CSS v4 · Framer Motion (static export) |
| Infrastructure | Docker (backend + Qdrant), Render Static Site (frontend) |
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
# Add your COHERE_API_KEY (free, no credit card: https://dashboard.cohere.com/api-keys)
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
