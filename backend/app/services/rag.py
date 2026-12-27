import hashlib
import json
import re
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings

DE_NORMALIZE = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
VECTOR_MIN_SCORE = 0.72


def normalize_de(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower().translate(DE_NORMALIZE)).strip()


def hash_query(query: str) -> str:
    return hashlib.sha256(normalize_de(query).encode()).hexdigest()[:16]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = 0.0
    na = 0.0
    nb = 0.0
    for x, y in zip(a, b):
        dot += x * y
        na += x * x
        nb += y * y
    if na <= 0.0 or nb <= 0.0:
        return 0.0
    return dot / ((na ** 0.5) * (nb ** 0.5))


def keyword_score(query: str, content: str) -> int:
    q = (query or "").strip().lower()
    content_lower = (content or "").lower()
    tokens = [t for t in re.split(r"\W+", q) if len(t) >= 3]
    if not tokens:
        tokens = [q] if q else []
    if q and q in content_lower:
        return len(tokens) + 2
    return sum(1 for t in tokens if t in content_lower)


def menu_item_content(item: dict) -> str:
    price = item.get("price")
    price_bit = f", {price:.2f} Euro" if isinstance(price, (int, float)) and price else ""
    desc = (item.get("description") or "").strip()
    desc_bit = f", {desc}" if desc else ""
    return f"{item.get('name', '')}{price_bit}{desc_bit}".strip()


def menu_hits_as_chunks(menu_items: list[dict], query: str, limit: int = 3) -> list[dict]:
    from app.services.menu_match import find_spoken_items

    hits = find_spoken_items(menu_items or [], query)
    results: list[dict] = []
    for it in hits[:limit]:
        content = menu_item_content(it)
        if content:
            results.append({"content": content, "source": "menu", "score": 1.0})
    return results


def merge_rag_hits(
    menu_hits: list[dict],
    vector_hits: list[dict],
    keyword_hits: list[dict],
    limit: int = 8,
) -> list[dict]:
    out: list[dict] = []
    seen: set[str] = set()

    def add(hit: dict, default_score: float = 0.0) -> None:
        content = re.sub(r"\s+", " ", (hit.get("content") or hit.get("text") or "").strip())
        if not content or content in seen:
            return
        seen.add(content)
        source = hit.get("source") or "website"
        try:
            score = float(hit.get("score") if hit.get("score") is not None else default_score)
        except (TypeError, ValueError):
            score = default_score
        out.append({"content": content, "source": source, "score": score})

    for h in menu_hits:
        add(h, 1.0)
    for h in vector_hits:
        try:
            score = float(h.get("score") or 0)
        except (TypeError, ValueError):
            score = 0.0
        if score >= VECTOR_MIN_SCORE:
            add(h, score)
    for h in keyword_hits:
        add(h, 0.4)
    return out[:limit]


def hybrid_retrieve(
    query: str,
    chunks: list[dict],
    menu_items: list[dict] | None = None,
    query_emb: list[float] | None = None,
    limit: int = 8,
) -> list[dict]:
    """In-memory hybrid retrieve: live menu ∪ cosine ∪ keyword. No XOR."""
    menu_hits = menu_hits_as_chunks(menu_items or [], query, limit=min(limit, 3))

    vector_hits: list[dict] = []
    if query_emb:
        scored: list[tuple[float, dict]] = []
        for c in chunks:
            emb = c.get("embedding")
            if not isinstance(emb, list) or not emb:
                continue
            score = cosine_similarity(query_emb, emb)
            if score >= VECTOR_MIN_SCORE:
                scored.append((score, c))
        scored.sort(key=lambda x: -x[0])
        for score, c in scored:
            vector_hits.append({
                "content": c.get("content") or "",
                "source": c.get("source") or "website",
                "score": score,
            })

    kw_scored: list[tuple[int, dict]] = []
    for c in chunks:
        content = c.get("content") or ""
        s = keyword_score(query, content)
        if s:
            kw_scored.append((s, c))
    kw_scored.sort(key=lambda x: (-x[0], len(x[1].get("content") or "")))
    keyword_hits = [
        {
            "content": c.get("content") or "",
            "source": c.get("source") or "website",
            "score": 0.4,
        }
        for _, c in kw_scored
    ]
    return merge_rag_hits(menu_hits, vector_hits, keyword_hits, limit=limit)


def format_rag_context(hits: list[dict], *, max_chars: int = 1800) -> str:
    parts: list[str] = []
    total = 0
    for h in hits or []:
        text = (h.get("content") or h.get("text") or "").strip()
        if not text and h.get("type") == "menu" and isinstance(h.get("item"), dict):
            text = menu_item_content(h["item"])
        if not text:
            continue
        snippet = re.sub(r"\s+", " ", text)[:500]
        if total + len(snippet) > max_chars:
            break
        parts.append(snippet)
        total += len(snippet)
    return "\n".join(parts)


def retrieve_keyword(
    query: str,
    chunks: list[dict],
    menu_items: list[dict] | None = None,
    limit: int = 5,
) -> list[dict]:
    """Voice-turn retrieve: keyword + live menu only. No embedding HTTP."""
    return hybrid_retrieve(query, chunks or [], menu_items or [], query_emb=None, limit=min(limit, 5))


async def retrieve_for_tenant(
    tenant_id: str,
    query: str,
    limit: int = 8,
    session: AsyncSession | None = None,
    redis=None,
    semantic: bool = True,
) -> list[dict]:
    if settings.use_local_json:
        return await _retrieve_local(str(tenant_id), query, limit, semantic=semantic)
    if session is None:
        return []
    return await search_knowledge(session, UUID(str(tenant_id)), query, redis=redis, limit=limit)


async def _retrieve_local(
    tenant_id: str, query: str, limit: int, *, semantic: bool = True
) -> list[dict]:
    from app import local_store as ls

    chunks = ls.list_rag_chunks(tenant_id)
    menu_items = ls.list_menu_items(tenant_id, limit=0)
    if not semantic:
        return retrieve_keyword(query, chunks, menu_items, limit=limit)
    query_emb = None
    if any(c.get("embedding") for c in chunks):
        query_emb = await _embed_query(query)
    return hybrid_retrieve(query, chunks, menu_items, query_emb, limit=limit)


async def ensure_chunk_embeddings(tenant_id: str) -> int:
    """Embed local JSON chunks that still lack a Gemini vector."""
    from app import local_store as ls

    if not settings.gemini_api_key:
        return 0
    chunks = ls.list_rag_chunks(tenant_id)
    missing = [c for c in chunks if (c.get("content") or "").strip() and not c.get("embedding")]
    if not missing:
        return 0
    vecs = await embed_texts([c["content"] for c in missing], task_type="RETRIEVAL_DOCUMENT")
    updates = [(c["id"], v) for c, v in zip(missing, vecs) if v]
    if updates:
        ls.set_rag_embeddings(updates)
    return len(updates)


async def search_knowledge(
    session: AsyncSession,
    tenant_id: UUID,
    query: str,
    redis=None,
    limit: int = 8,
) -> list[dict]:
    nq = f"%{normalize_de(query)}%"
    tid = str(tenant_id)

    menu_rows = await session.execute(
        text("""
            SELECT id, name, category, price, description, vegetarian, available, aliases
            FROM menu_items
            WHERE tenant_id = :tid AND available = true
            ORDER BY name
            LIMIT 200
        """),
        {"tid": tid},
    )
    menu_items = [dict(r) for r in menu_rows.mappings().all()]
    menu_hits = menu_hits_as_chunks(menu_items, query, limit=min(limit, 3))

    cache_key = f"tenant:{tenant_id}:ragcache:{hash_query(query)}"
    if redis:
        cached = await redis.get(cache_key)
        if cached:
            try:
                return json.loads(cached)
            except (TypeError, json.JSONDecodeError):
                pass

    vector_hits: list[dict] = []
    emb = await _embed_query(query)
    if emb:
        vec_rows = await session.execute(
            text("""
                SELECT content, source, metadata, 1 - (embedding <=> :emb::vector) AS score
                FROM rag_chunks
                WHERE tenant_id = :tid AND embedding IS NOT NULL
                ORDER BY embedding <=> :emb::vector
                LIMIT :lim
            """),
            {"tid": tid, "emb": json.dumps(emb), "lim": limit},
        )
        for r in vec_rows.mappings().all():
            row = dict(r)
            meta = row.get("metadata") or {}
            if isinstance(meta, str):
                try:
                    meta = json.loads(meta)
                except json.JSONDecodeError:
                    meta = {}
            source = row.get("source") or (meta.get("source") if isinstance(meta, dict) else None) or "website"
            vector_hits.append({
                "content": row.get("content") or "",
                "source": source,
                "score": float(row.get("score") or 0),
            })

    kw_rows = await session.execute(
        text("""
            SELECT content, source, metadata
            FROM rag_chunks
            WHERE tenant_id = :tid AND lower(content) LIKE :q
            LIMIT :lim
        """),
        {"tid": tid, "q": nq, "lim": limit},
    )
    keyword_hits: list[dict] = []
    for r in kw_rows.mappings().all():
        row = dict(r)
        meta = row.get("metadata") or {}
        if isinstance(meta, str):
            try:
                meta = json.loads(meta)
            except json.JSONDecodeError:
                meta = {}
        source = row.get("source") or (meta.get("source") if isinstance(meta, dict) else None) or "website"
        keyword_hits.append({
            "content": row.get("content") or "",
            "source": source,
            "score": 0.4,
        })

    results = merge_rag_hits(menu_hits, vector_hits, keyword_hits, limit=limit)
    if redis and results:
        await redis.setex(cache_key, 3600, json.dumps(results))
    return results


async def _embed_query(query: str) -> list[float] | None:
    vectors = await embed_texts([query], task_type="RETRIEVAL_QUERY")
    return vectors[0] if vectors else None


async def embed_texts(
    texts: list[str],
    *,
    task_type: str = "RETRIEVAL_DOCUMENT",
) -> list[list[float] | None]:
    """Batch-embed for onboarding/retrieve; Gemini first, OpenAI fallback."""
    cleaned = [(t or "").strip()[:8000] for t in texts]
    if not cleaned:
        return []

    if settings.gemini_api_key:
        try:
            from app.services.gemini_service import embed_gemini_texts

            return await embed_gemini_texts(cleaned, task_type=task_type)
        except Exception:
            pass

    if settings.openai_api_key:
        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=settings.openai_api_key)
            resp = await client.embeddings.create(model=settings.embedding_model, input=cleaned)
            by_idx = {d.index: d.embedding for d in resp.data}
            return [by_idx.get(i) for i in range(len(cleaned))]
        except Exception:
            return [None] * len(cleaned)

    return [None] * len(cleaned)


async def build_knowledge_preview_db(
    session: AsyncSession,
    tenant_id: UUID,
    *,
    max_chars: int = 1800,
    primary_language: str | None = None,
) -> str:
    rows = await session.execute(
        text(
            "SELECT source, content FROM rag_chunks WHERE tenant_id = :tid ORDER BY created_at DESC LIMIT 40"
        ),
        {"tid": str(tenant_id)},
    )
    chunks = [dict(r) for r in rows.mappings().all()]
    if primary_language == "tr":
        priority = ("rag_tr", "hotel_facts", "booking_com", "rag_de", "website", "menu")
    else:
        priority = ("rag_de", "hotel_facts", "booking_com", "rag_tr", "website", "menu")

    def sort_key(c: dict) -> tuple:
        src = c.get("source") or "website"
        return (priority.index(src) if src in priority else len(priority), len(c.get("content") or ""))

    chunks.sort(key=sort_key)
    parts: list[str] = []
    total = 0
    for c in chunks[:10]:
        text_snip = re.sub(r"\s+", " ", (c.get("content") or "").strip())
        if not text_snip:
            continue
        snippet = text_snip[:420]
        if total + len(snippet) > max_chars:
            break
        parts.append(snippet)
        total += len(snippet)
    return " | ".join(parts)
