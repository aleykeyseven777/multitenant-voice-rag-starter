# Multi-Tenant Voice & Hybrid-RAG Starter

Clean, modular FastAPI backend architecture for **multi-tenant conversational & voice AI workflows** — featuring PostgreSQL Row-Level Security (`RLS`), hybrid SQL + `pgvector` retrieval, deterministic menu/entity matching, spoken-price formatting, and fictional demo tenants.

## Architecture Highlights

- **Strict Multi-Tenant Isolation:** PostgreSQL Row-Level Security (`db/schema_rls.sql`) plus isolated local JSON store mode (`USE_LOCAL_JSON=true`) for zero-infrastructure local testing.
- **Hybrid RAG Retrieval (`backend/app/services/rag.py`):** Merges structured catalog hits with semantic cosine-similarity & keyword FAQ retrieval, keeping prompt grounding strictly bounded to verified knowledge blocks.
- **Voice-First Utilities:** Deterministic spoken-item extraction (`menu_match.py`), German speech formatting for prices/numbers (`price_speech.py`), spoken address normalization (`address_normalize.py`), turn timing & response coordination (`agents/`).
- **3 Fictional Demo Tenants:** `forno-volt` (restaurant), `schnittwerk` (barbershop), `klarline` (service desk) — zero real customer data.

```mermaid
flowchart LR
    Client["Voice / Web Client"] --> API["FastAPI API (backend/app/main.py)"]
    API --> Match["Deterministic Matcher (menu_match / address_normalize)"]
    API --> RAG["Hybrid RAG (SQL Catalog + pgvector Cosine)"]
    RAG --> Prompt["Grounded Prompt Builder"]
    API --> Store["PostgreSQL RLS / Local Tenant Store"]
    Prompt --> Speech["Speech Formatter (price_speech.py)"]
```

## Quick Start & Tests

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -v
```

Start the API locally:

```bash
uvicorn app.main:app --reload --port 8000
```

## Author

**Ali Kemal Seven** — [alikemalseven.com](https://alikemalseven.com)
