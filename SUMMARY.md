# Rafiq-AI — Project Summary

**What it is:** A FastAPI-based virtual assistant for the Nuit de l'Info 2025 challenge. It serves a modern web UI, routes chats through an LLM, and answers from either a Qdrant vector database (default) or a user-provided custom knowledge base. Language detection handles Hassaniya inputs with optional translation.

## Tech Stack
- **Backend:** FastAPI, Uvicorn, Pydantic, python-dotenv.
- **LLM & Retrieval:** LangChain (ChatOpenAI, OpenAIEmbeddings, RecursiveCharacterTextSplitter, ChatPromptTemplate, Document), GPT-4o / GPT-4o-mini via OpenAI, Qwen3-Embedding-4B via OpenRouter, FAISS (in-memory), Qdrant (external vector DB).
- **Frontend:** Vanilla HTML/CSS/JS, marked.js for Markdown rendering.
- **Data/PDF processing:** LangChain PyPDFLoader, custom chunking with GPT-4o, JSON output parsing.
- **Packaging/Infra:** Dockerfile for the backend, docker-compose to run Qdrant + backend together.

## Key Files & Directories
- `app.py` — FastAPI app, session handling, language detection, retrieval, and chat orchestration. Serves `frontend/index.html`.
- `frontend/` — `index.html`, `style.css`, `script.js` for the UI (chat, knowledge upload, citations).
- `scripts/` — Utility pipeline:
  - `llm_chunker.py`: Splits PDFs in `Knowledge base/` into titled sections using GPT-4o; outputs `scripts/llm_chunks_all.json`.
  - `combine_data.py`: Merges legacy `scripts/data.json` chunks with LLM chunks into `scripts/final_combined_data.json`.
  - `ingest_llm_chunks.py`: Loads `final_combined_data.json` into Qdrant using Qwen3 embeddings via OpenRouter; batching and optional force recreate.
  - `combine_data.json`, `final_combined_data.json`, `llm_chunks_all.json`, `data.json`: Intermediate/ingestion-ready datasets.
- `Knowledge base/` — Source PDFs to chunk: `La-Nuit-de-lInfo-2025-Sujet.pdf`, `N2I2025_WarmUp.pdf`.
- `Dockerfile`, `docker-compose.yml` — Containerization for backend and Qdrant.
- `requirements_api.txt` — Python dependencies for the backend and scripts.

## Runtime Configuration (env)
- `OPENAI_API_KEY` — Required by backend and `llm_chunker.py` for GPT-4o/4o-mini.
- `OPENROUTER_API_KEY` — Required by backend embeddings and `ingest_llm_chunks.py`; also exported as `OPENAI_API_KEY` inside the ingest script for compatibility.
- `QDRANT_URL` (default `http://localhost:6333`) and `QDRANT_API_KEY` (optional if local) — Vector DB endpoint.
- `COLLECTION_NAME` — Hardcoded as `finalDB` in `app.py` and ingest script.
- In `scripts/ingest_llm_chunks.py`: `FORCE_RECREATE` (default true) to rebuild collection on first batch; `BATCH_SIZE` (default 100).

## How It Works
1. **Session setup:** Frontend calls `GET /session/new` to get a `session_id` stored in-memory on the backend.
2. **Knowledge modes:**
   - **Default (Qdrant):** Queries go to Qdrant collection `finalDB` using Qwen embeddings; top-4 docs feed the prompt.
   - **Custom:** User text is split (RecursiveCharacterTextSplitter, 1000 chars, 200 overlap), stored per-session in FAISS, and used instead of Qdrant.
3. **Language handling:** `chat` endpoint detects Hassaniya vs French/English via GPT-4o-mini; Hassaniya is translated to French for search and optionally translated back for answers.
4. **Prompting:** System prompt in `app.py` enforces French, Markdown, friendly tone, and emojis; recent history (last 5 exchanges) is injected.
5. **Citations:** Returned documents are trimmed to 200 chars and surfaced in the UI with mode metadata.

## API Surface (FastAPI)
- `GET /session/new` — Create a session id.
- `DELETE /session/{session_id}` — Clear session data (including custom FAISS store and history).
- `POST /add-knowledge` — Body `{session_id, text}`; stores custom chunks in FAISS; switches mode to `custom`.
- `POST /chat` — Body `{session_id, message}`; runs detection, retrieval (custom or Qdrant), LLM answer, optional Hassaniya translation; returns `{answer, sources[], mode, detected_language}`.
- `GET /` — Serves `frontend/index.html`.
- Static assets served under `/static` from `frontend/`.

## Frontend Behavior (`frontend/script.js`)
- Initializes a session on load; handles add/reset of custom knowledge; toggles mode badge (`Défi National` vs `Base Personnalisée`).
- Sends chat messages to `/chat`, renders Markdown replies with marked.js, shows typing indicator, and collapsible citation list.
- Basic error feedback via status bar and fallback bot error message.

## Data Pipeline Usage
1. Place PDFs in `Knowledge base/`.
2. Run `python scripts/llm_chunker.py` (requires GPT-4o) to produce `scripts/llm_chunks_all.json`.
3. Run `python scripts/combine_data.py` to merge with `scripts/data.json` into `scripts/final_combined_data.json`.
4. Run `python scripts/ingest_llm_chunks.py` to push vectors to Qdrant (`finalDB`).
5. Start backend pointing to the populated Qdrant instance.

## Running the App
- **Local (without Docker):**
  1. `pip install -r requirements_api.txt`
  2. Create `.env` with keys above.
  3. `python app.py` (serves on `http://localhost:8000`; open `frontend/index.html` or `http://localhost:8000`).
- **Docker Compose:** `docker-compose up --build` (starts Qdrant + backend; frontend served from backend at port 8000).

## Notes & Considerations
- Sessions and custom FAISS stores live in-memory; restarting the backend drops them.
- Qdrant collection name is fixed (`finalDB`); align ingestion and runtime configs.
- Embeddings and LLM calls require network access to OpenRouter/OpenAI; ensure keys are set.
- PDF chunking via GPT-4o can be costly; review `llm_chunker.py` prompt before large runs.
- Frontend fetch base URL is hardcoded to `http://localhost:8000`; adjust if deploying elsewhere.

## Quick Reference Commands
- Start backend locally: `python app.py`
- Start via Docker Compose: `docker-compose up --build`
- Recreate Qdrant collection from data: `python scripts/ingest_llm_chunks.py`
- Generate new chunks from PDFs: `python scripts/llm_chunker.py`
