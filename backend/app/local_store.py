"""Lokaler JSON-Speicher (Windows ohne Docker/Postgres)."""
import json
import os
import re
import shutil
import tempfile
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # /app (Docker) or backend/ (host)
_parent_data = ROOT.parent / "data" / "callmenu-local.json"
_backend_data = ROOT / "data" / "callmenu-local.json"
_seed_data = ROOT / "data" / "callmenu-seed.json"

_base_db = (
    _parent_data if _parent_data.exists()
    else (_backend_data if _backend_data.exists()
    else _seed_data)
)

if os.environ.get("VERCEL"):
    DB_PATH = Path(tempfile.gettempdir()) / "callmenu-local.json"
    if not DB_PATH.exists() and _base_db.exists():
        try:
            shutil.copy(_base_db, DB_PATH)
        except Exception:
            pass
else:
    DB_PATH = _base_db

DEFAULT = {
    "leads": [],
    "tenants": [],
    "menu_items": [],
    "rag_chunks": [],
    "customers": [],
    "orders": [],
    "call_sessions": {},
    "sales_users": [],
}


def create_lead_record(data: dict) -> dict:
    db = _load()
    lead = {
        "id": data.get("id") or gen_id("lead"),
        "full_name": data.get("full_name", ""),
        "business_name": data.get("business_name", ""),
        "email": data.get("email", ""),
        "phone": data.get("phone", ""),
        "website_url": data.get("website_url", ""),
        "playbook": data.get("playbook", "order"),
        "consent_given": bool(data.get("consent_given", False)),
        "utm_source": data.get("utm_source"),
        "utm_medium": data.get("utm_medium"),
        "utm_campaign": data.get("utm_campaign"),
        "utm_content": data.get("utm_content"),
        "utm_term": data.get("utm_term"),
        "gclid": data.get("gclid"),
        "fbclid": data.get("fbclid"),
        "ttclid": data.get("ttclid"),
        "referrer": data.get("referrer"),
        "landing_page": data.get("landing_page"),
        "status": data.get("status", "new"),
        "created_at": datetime.utcnow().isoformat(),
    }
    db.setdefault("leads", []).append(lead)
    _save(db)
    return lead


def _load() -> dict:
    if not DB_PATH.exists():
        if _base_db.exists():
            try:
                with open(_base_db, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        try:
            DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            _save(DEFAULT.copy())
        except Exception:
            return DEFAULT.copy()
    try:
        with open(DB_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        if _base_db.exists():
            try:
                with open(_base_db, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return DEFAULT.copy()


def _save(db: dict) -> None:
    try:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(DB_PATH, "w", encoding="utf-8") as f:
            json.dump(db, f, indent=2, ensure_ascii=False)
    except OSError:
        tmp_file = Path(tempfile.gettempdir()) / "callmenu-local.json"
        try:
            tmp_file.parent.mkdir(parents=True, exist_ok=True)
            with open(tmp_file, "w", encoding="utf-8") as f:
                json.dump(db, f, indent=2, ensure_ascii=False)
        except Exception:
            pass


def gen_id(prefix: str = "") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}" if prefix else str(uuid.uuid4())


def normalize_phone(phone: str) -> str:
    return re.sub(r"\D", "", phone or "")


def list_tenants() -> list[dict]:
    return _load()["tenants"]


TENANT_SLUG_ALIASES = {
    "fornovolt": "forno-volt",
}


def get_tenant(tenant_id: str) -> dict | None:
    """Resolve by UUID, slug, or alias."""
    key = (tenant_id or "").strip().lower()
    if not key:
        return None
    resolved = TENANT_SLUG_ALIASES.get(key, key)
    tenants = _load().get("tenants") or []
    for t in tenants:
        tid = str(t.get("id") or "").strip().lower()
        tslug = str(t.get("slug") or "").strip().lower()
        if tid == key or tslug == key or tslug == resolved:
            return t
    return None


def resolve_tenant_id(tenant_id: str) -> str:
    """Always return the canonical UUID for a tenant ID or slug."""
    t = get_tenant(tenant_id)
    return t["id"] if t else (tenant_id or "").strip()


def get_tenant_by_slug(slug: str) -> dict | None:
    return get_tenant(slug)


def create_tenant(slug: str, name: str, website_url: str, phone: str | None, voice_config: dict, prompt_config: dict) -> dict:
    db = _load()
    tenant = {
        "id": str(uuid.uuid4()),
        "slug": slug,
        "name": name,
        "website_url": website_url,
        "phone": phone,
        "status": "onboarding",
        "onboarding_progress": {"step": "queued", "percent": 0},
        "voice_config": voice_config,
        "prompt_config": prompt_config,
        "brand_config": {},
        "created_at": datetime.utcnow().isoformat(),
    }
    db["tenants"].append(tenant)
    _save(db)
    return tenant


def update_tenant(tenant_id: str, **fields) -> dict | None:
    db = _load()
    for t in db["tenants"]:
        if t["id"] == tenant_id:
            t.update(fields)
            t["updated_at"] = datetime.utcnow().isoformat()
            _save(db)
            return t
    return None


def _normalize_menu_name(name: str) -> str:
    return re.sub(r"\s+", " ", (name or "").lower().strip())


def upsert_menu_items(tenant_id: str, items: list[dict]) -> None:
    db = _load()
    db["menu_items"] = [m for m in db["menu_items"] if m["tenant_id"] != tenant_id]
    for it in items:
        db["menu_items"].append({
            "id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "name": it.get("name", "Artikel"),
            "category": it.get("category", ""),
            "price": float(it.get("price", 0)),
            "description": it.get("description", ""),
            "vegetarian": bool(it.get("vegetarian", False)),
            "available": True,
            "aliases": it.get("aliases", []),
        })
    _save(db)


def merge_menu_items(tenant_id: str, items: list[dict]) -> int:
    """Merge scraped items by normalized name; keep existing entries when scrape is thin."""
    if not items:
        return 0
    db = _load()
    existing = [m for m in db["menu_items"] if m["tenant_id"] == tenant_id]
    by_name = {_normalize_menu_name(m["name"]): m for m in existing}
    added = 0
    for it in items:
        key = _normalize_menu_name(it.get("name", ""))
        if not key:
            continue
        if key in by_name:
            row = by_name[key]
            if it.get("description") and not row.get("description"):
                row["description"] = it["description"]
            if it.get("category") and not row.get("category"):
                row["category"] = it["category"]
            if it.get("price") and not row.get("price"):
                row["price"] = float(it["price"])
            new_aliases = set(row.get("aliases") or []) | set(it.get("aliases") or [])
            row["aliases"] = sorted(new_aliases)
            continue
        row = {
            "id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "name": it.get("name", "Artikel"),
            "category": it.get("category", ""),
            "price": float(it.get("price", 0)),
            "description": it.get("description", ""),
            "vegetarian": bool(it.get("vegetarian", False)),
            "available": True,
            "aliases": it.get("aliases", []),
        }
        db["menu_items"].append(row)
        by_name[key] = row
        added += 1
    _save(db)
    return added


def add_rag_chunks(
    tenant_id: str,
    chunks: list[str] | list[dict],
    source: str = "website",
) -> None:
    db = _load()
    for c in chunks:
        if isinstance(c, dict):
            content = c.get("content", "")
            meta = c.get("metadata") or {}
            src = meta.get("source", source)
        else:
            content = c
            meta = {}
            src = source
        row = {
            "id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "source": src,
            "content": content,
            "metadata": meta,
        }
        if isinstance(c, dict) and c.get("embedding"):
            row["embedding"] = c["embedding"]
        db["rag_chunks"].append(row)
    _save(db)


def list_rag_chunks(tenant_id: str) -> list[dict]:
    return [c for c in _load()["rag_chunks"] if c.get("tenant_id") == tenant_id]


def set_rag_embeddings(updates: list[tuple[str, list[float]]]) -> None:
    if not updates:
        return
    by_id = {i: e for i, e in updates}
    db = _load()
    changed = False
    for c in db["rag_chunks"]:
        emb = by_id.get(c.get("id"))
        if emb:
            c["embedding"] = emb
            changed = True
    if changed:
        _save(db)


def replace_rag_chunks(tenant_id: str, source_prefix: str | None = None) -> None:
    """Remove RAG chunks for tenant; optionally filter by source."""
    db = _load()
    if source_prefix:
        db["rag_chunks"] = [
            c for c in db["rag_chunks"]
            if c["tenant_id"] != tenant_id or not (c.get("source") or "").startswith(source_prefix)
        ]
    else:
        db["rag_chunks"] = [c for c in db["rag_chunks"] if c["tenant_id"] != tenant_id]
    _save(db)


_menu_cache: dict[str, list[dict]] = {}


def _menu_items_for(tenant_id: str) -> list[dict]:
    real_id = resolve_tenant_id(tenant_id)
    if real_id not in _menu_cache:
        _menu_cache[real_id] = [
            m for m in _load()["menu_items"] if m["tenant_id"] == real_id
        ]
    return _menu_cache[real_id]


def warm_menu_cache() -> None:
    db = _load()
    _menu_cache.clear()
    for m in db["menu_items"]:
        tid = m["tenant_id"]
        _menu_cache.setdefault(tid, []).append(m)


def list_menu_items(tenant_id: str, limit: int = 40) -> list[dict]:
    items = _menu_items_for(tenant_id)
    return items[:limit] if limit else items


def get_menu_item(tenant_id: str, name: str) -> dict | None:
    from app.services.menu_match import find_menu_item

    real_id = resolve_tenant_id(tenant_id)
    return find_menu_item(_menu_items_for(real_id), real_id, name)


def _menu_rag_hits(tenant_id: str, query: str, limit: int = 3) -> list[dict]:
    """Match the query against menu items so price/availability questions
    (e.g. "was kostet die Margherita") are grounded by the actual menu, not
    only by separately-ingested FAQ/website RAG chunks.
    """
    from app.services.menu_match import find_spoken_items

    items = _menu_items_for(tenant_id)
    hits = find_spoken_items(items, query)
    if not hits:
        return []
    results = []
    for it in hits[:limit]:
        price = it.get("price")
        price_bit = f", {price:.2f} Euro" if isinstance(price, (int, float)) and price else ""
        desc = (it.get("description") or "").strip()
        desc_bit = f", {desc}" if desc else ""
        content = f"{it.get('name', '')}{price_bit}{desc_bit}"
        results.append({"content": content, "source": "menu", "metadata": {}})
    return results


def search_rag(tenant_id: str, query: str, limit: int = 8) -> list[dict]:
    real_id = resolve_tenant_id(tenant_id)
    menu_hits = _menu_rag_hits(real_id, query, limit=min(limit, 3))
    q = (query or "").strip().lower()
    tokens = [t for t in re.split(r"\W+", q) if len(t) >= 3]
    if not tokens:
        tokens = [q] if q else []
    scored: list[tuple[int, dict]] = []
    for c in _load()["rag_chunks"]:
        if c["tenant_id"] != real_id:
            continue
        content_lower = (c.get("content") or "").lower()
        if q and q in content_lower:
            scored.append((len(tokens) + 2, c))
            continue
        score = sum(1 for t in tokens if t in content_lower)
        if score:
            scored.append((score, c))
    scored.sort(key=lambda x: (-x[0], len(x[1].get("content", ""))))
    chunk_hits = [c for _, c in scored]
    remaining = max(0, limit - len(menu_hits))
    return menu_hits + chunk_hits[:remaining]


def count_rag_stats(tenant_id: str) -> dict:
    chunks = [c for c in _load()["rag_chunks"] if c["tenant_id"] == tenant_id]
    by_source: dict[str, int] = {}
    for c in chunks:
        src = c.get("source") or "website"
        by_source[src] = by_source.get(src, 0) + 1
    return {
        "total": len(chunks),
        "bookingChunks": by_source.get("booking_com", 0),
        "websiteChunks": by_source.get("website", 0),
        "ragTrChunks": by_source.get("rag_tr", 0),
        "ragDeChunks": by_source.get("rag_de", 0),
    }


def build_knowledge_preview(
    tenant_id: str,
    max_chars: int = 1800,
    primary_language: str | None = None,
) -> str:
    chunks = [c for c in _load()["rag_chunks"] if c["tenant_id"] == tenant_id]
    if primary_language == "tr":
        priority = ("rag_tr", "hotel_facts", "booking_com", "rag_de", "website", "menu")
    else:
        priority = ("rag_de", "hotel_facts", "booking_com", "rag_tr", "website", "menu")
    chunks.sort(
        key=lambda c: (
            priority.index(c.get("source", "website"))
            if c.get("source") in priority
            else len(priority),
            len(c.get("content", "")),
        )
    )
    parts: list[str] = []
    total = 0
    for c in chunks[:10]:
        text = re.sub(r"\s+", " ", (c.get("content") or "").strip())
        if not text:
            continue
        snippet = text[:420]
        if total + len(snippet) > max_chars:
            break
        parts.append(snippet)
        total += len(snippet)
    return " | ".join(parts)


def list_demo_callers(tenant_id: str) -> list[dict]:
    callers: list[dict] = []
    for c in _load()["customers"]:
        if c["tenant_id"] != tenant_id:
            continue
        info = lookup_customer(tenant_id, c["phone"])
        callers.append({
            "id": c["id"],
            "name": c["name"],
            "phone": c["phone"],
            "isRegular": True,
            "lastOrder": info.get("lastOrder"),
        })
    callers.append({
        "id": "new",
        "name": "Neuer Anrufer",
        "phone": "",
        "isRegular": False,
        "lastOrder": None,
    })
    return callers


def lookup_customer(tenant_id: str, phone: str) -> dict:
    norm = normalize_phone(phone)
    customer = next(
        (c for c in _load()["customers"] if c["tenant_id"] == tenant_id and c["phone_normalized"] == norm),
        None,
    )
    last_order = None
    if customer:
        orders = [o for o in _load()["orders"] if o.get("customer_id") == customer["id"]]
        if orders:
            lo = orders[-1]
            items = lo.get("items", [])
            last_order = {
                "items": _format_order_items_with_notes(items),
                "type": lo.get("type", "delivery"),
                "total": lo.get("total", 0),
                "paymentMethod": lo.get("payment_method") or lo.get("paymentMethod") or "",
            }
    return {
        "found": bool(customer),
        "isNew": not bool(customer),
        "customer": {
            "name": customer["name"],
            "address": customer.get("address", ""),
            "phone": customer.get("phone") or phone,
        } if customer else None,
        "lastOrder": last_order,
    }


def _format_order_items_with_notes(items: list) -> str:
    parts = []
    for i in items or []:
        if not isinstance(i, dict):
            continue
        qty = i.get("qty", 1)
        name = i.get("name", "")
        note = (i.get("note") or "").strip()
        if note:
            parts.append(f"{qty}x {name} ({note})")
        else:
            parts.append(f"{qty}x {name}")
    return ", ".join(parts)


def upsert_customer(
    tenant_id: str,
    phone: str,
    name: str = "",
    address: str = "",
) -> dict | None:
    """Create or update customer by normalized phone (Kundenkartei simulation)."""
    norm = normalize_phone(phone)
    if not norm:
        return None
    db = _load()
    existing = next(
        (
            c
            for c in db["customers"]
            if c.get("tenant_id") == tenant_id and c.get("phone_normalized") == norm
        ),
        None,
    )
    now = datetime.utcnow().isoformat()
    display_phone = (phone or "").strip() or norm
    if existing:
        if name:
            existing["name"] = name
        if address:
            existing["address"] = address
        existing["phone"] = display_phone
        existing["phone_normalized"] = norm
        existing["updated_at"] = now
        _save(db)
        return existing
    customer = {
        "id": str(uuid.uuid4()),
        "tenant_id": tenant_id,
        "name": name or "Gast",
        "phone": display_phone,
        "phone_normalized": norm,
        "address": address or "",
        "created_at": now,
        "updated_at": now,
    }
    db["customers"].append(customer)
    _save(db)
    return customer


def get_call_session(session_id: str) -> dict | None:
    return _load()["call_sessions"].get(session_id)


def ensure_call_session(session_id: str, tenant_id: str, phone: str = "") -> dict:
    db = _load()
    if session_id not in db["call_sessions"]:
        db["call_sessions"][session_id] = {
            "id": session_id,
            "tenant_id": tenant_id,
            "phone": phone,
            "cart": [],
            "type": "delivery",
            "status": "active",
            "draft_name": "",
            "draft_address": "",
            "draft_phone": phone or "",
            "address_confirmed": False,
            "delivery_info_asked": False,
            "order_capture_complete": False,
            "payment_method": "",
            "paid": False,
            "awaiting_payment": False,
            "fulfillment_confirmed": False,
            "more_items_done": False,
            "upsell_asked": False,
            "note": "",
            "is_new": True,
            "preferred_addressing": "du",
            "preferred_name": "",
            "conversation_phase": "greeting",
            "session_language": None,
            "dialogue": [],
        }
        _save(db)
    return db["call_sessions"][session_id]


def advance_conversation_phase(session_id: str, phase: str) -> dict:
    valid = {"language_choice", "greeting", "rapport", "ordering"}
    if phase not in valid:
        phase = "ordering"
    return update_call_session(session_id, conversation_phase=phase)


_MAX_DIALOGUE = 10


def append_dialogue(session_id: str, role: str, text: str) -> dict:
    cleaned = (text or "").strip()
    if not cleaned:
        return get_call_session(session_id) or {}
    session = get_call_session(session_id) or {}
    dialogue = list(session.get("dialogue") or [])
    dialogue.append({"role": role, "text": cleaned})
    return update_call_session(session_id, dialogue=dialogue[-_MAX_DIALOGUE:])


def update_call_session(session_id: str, **fields) -> dict:
    db = _load()
    s = db["call_sessions"].setdefault(session_id, {"cart": []})
    s.update(fields)
    s["updated_at"] = datetime.utcnow().isoformat()
    _save(db)
    return s


def list_orders(tenant_id: str, status: str | None = None) -> list[dict]:
    orders = [o for o in _load()["orders"] if o.get("tenant_id") == tenant_id]
    if status:
        orders = [o for o in orders if o.get("status") == status]
    return sorted(orders, key=lambda o: o.get("created_at", ""), reverse=True)


def update_order_status(tenant_id: str, order_id: str, status: str) -> dict | None:
    db = _load()
    for o in db["orders"]:
        if o.get("tenant_id") == tenant_id and o.get("id") == order_id:
            o["status"] = status
            o["updated_at"] = datetime.utcnow().isoformat()
            _save(db)
            return o
    return None


def save_order(tenant_id: str, session: dict) -> dict:
    db = _load()
    cart = session.get("cart", [])
    subtotal = sum(l["price"] * l["qty"] for l in cart)
    order_id = str(uuid.uuid4())
    from app.services.menu_match import order_number_from_id

    phone_raw = (
        (session.get("draft_phone") or "").strip()
        or (session.get("phone") or "").strip()
    )
    name = (session.get("draft_name") or session.get("preferred_name") or "").strip() or "Gast"
    address = (session.get("draft_address") or "").strip()
    payment = (session.get("payment_method") or "").strip()

    customer_id = None
    if normalize_phone(phone_raw):
        # Upsert into same db snapshot so we don't race _load/_save
        norm = normalize_phone(phone_raw)
        existing = next(
            (
                c
                for c in db["customers"]
                if c.get("tenant_id") == tenant_id and c.get("phone_normalized") == norm
            ),
            None,
        )
        now = datetime.utcnow().isoformat()
        if existing:
            if name and name != "Gast":
                existing["name"] = name
            if address:
                existing["address"] = address
            existing["phone"] = phone_raw
            existing["phone_normalized"] = norm
            existing["updated_at"] = now
            customer_id = existing["id"]
        else:
            customer_id = str(uuid.uuid4())
            db["customers"].append(
                {
                    "id": customer_id,
                    "tenant_id": tenant_id,
                    "name": name,
                    "phone": phone_raw,
                    "phone_normalized": norm,
                    "address": address,
                    "source": "voice",
                    "created_at": now,
                    "updated_at": now,
                }
            )

    order = {
        "id": order_id,
        "order_number": order_number_from_id(order_id),
        "tenant_id": tenant_id,
        "customer_id": customer_id,
        "customer_name": name,
        "customer_phone": phone_raw,
        "type": session.get("type", "delivery"),
        "items": cart,
        "note": session.get("note", ""),
        "payment_method": payment,
        "subtotal": subtotal,
        "total": subtotal,
        "status": "neu",
        "source": "voice",
        "call_session_id": session["id"],
        "created_at": datetime.utcnow().isoformat(),
    }
    db["orders"].append(order)
    session["status"] = "completed"
    session["order_id"] = order["id"]
    db["call_sessions"][session["id"]] = session
    _save(db)
    return order


def poll_onboarding_jobs() -> list[dict]:
    return [
        {"tenant_id": t["id"], "website_url": t["website_url"]}
        for t in _load()["tenants"]
        if t["status"] == "onboarding" and t.get("onboarding_progress", {}).get("step") == "queued"
    ]