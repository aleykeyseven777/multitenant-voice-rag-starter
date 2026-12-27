"""Multi-Tenant Voice & Hybrid-RAG Starter API."""
from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app import local_store as ls
from app.services.menu_match import find_spoken_items
from app.services.price_speech import speechify_text


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ls.warm_menu_cache()
    yield


app = FastAPI(
    title="Multi-Tenant Voice & Hybrid-RAG Starter",
    version="0.1.0",
    lifespan=lifespan,
)


class RagQuery(BaseModel):
    query: str
    limit: int = 5


class MenuMatchRequest(BaseModel):
    utterance: str


@app.get("/api/health")
async def health() -> dict:
    return {"ok": True, "service": "multitenant-voice-rag-starter"}


@app.get("/api/tenants")
async def list_tenants() -> list[dict]:
    return [
        {"id": t.get("id"), "slug": t.get("slug"), "name": t.get("name")}
        for t in ls.list_tenants()
    ]


@app.post("/api/tenants/{slug}/rag/search")
async def rag_search(slug: str, body: RagQuery) -> dict:
    tenant = ls.get_tenant_by_slug(slug)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    hits = ls.search_rag(tenant["id"], body.query, limit=body.limit)
    return {"tenant": slug, "query": body.query, "hits": hits}


@app.post("/api/tenants/{slug}/menu/match")
async def menu_match(slug: str, body: MenuMatchRequest) -> dict:
    tenant = ls.get_tenant_by_slug(slug)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    items = ls.list_menu_items(tenant["id"])
    matched = find_spoken_items(items, body.utterance)
    return {"tenant": slug, "utterance": body.utterance, "matched": matched}


@app.get("/api/speech/format")
async def format_speech(text: str) -> dict:
    return {"input": text, "spoken": speechify_text(text)}
