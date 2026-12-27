"""Seed KLARLINE — fiktiver Kundenservice / Rückruf-Desk (support playbook)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import local_store as ls  # noqa: E402
from app.services.menu_scraper import build_menu_rag_chunks  # noqa: E402

TENANT_SLUG = "klarline"
NAME = "Klarline Service"

BRAND = {
    "logo_url": "",
    "favicon_url": "",
    "primary_color": "#2563EB",
    "accent_color": "#0F172A",
    "background_color": "#F1F5F9",
    "font_family": "ui-sans-serif, system-ui, sans-serif",
}

VOICE = {
    "voice_id": "eve",
    "provider": "xai",
    "preset": "professional",
    "vad_silence_ms": 1800,
}

PROMPT = {
    "agent_name": "Sam",
    "preset": "professional",
    "temperature": 0.4,
    "business_type": "support",
    "playbook": "support",
    "llm_provider": "xai",
    "llm_model": "grok-3-fast",
    "greeting_hint": (
        "Klarline Service — Kundenservice am Telefon. Du bist Sam: ruhig, klar, Siezen. "
        "FAQ aus der Wissensbasis, sonst Ticket/Rückruf aufnehmen. "
        "Niemals Bestellstatus, Tracking oder Gutschriften erfinden."
    ),
}

# Optional structured “topics” / service products for price-like FAQ
MENU: list[dict] = [
    {
        "name": "Rückruf Standard",
        "category": "Service",
        "price": 0.0,
        "description": "Rückruf durch Fachteam innerhalb eines Werktags (Demo-Policy)",
        "vegetarian": True,
        "aliases": ["rückruf", "rueckruf", "callback", "zurückrufen"],
    },
    {
        "name": "Rückruf Priorität",
        "category": "Service",
        "price": 0.0,
        "description": "Dringender Rückruf — Notiz mit Priorität (Demo)",
        "vegetarian": True,
        "aliases": ["dringend", "sofort rückruf", "eilig"],
    },
    {
        "name": "Reklamation aufnehmen",
        "category": "Service",
        "price": 0.0,
        "description": "Reklamation/Ticket dokumentieren für Nachbearbeitung",
        "vegetarian": True,
        "aliases": ["reklamation", "beschwerde", "reklamieren", "problem"],
    },
]

KNOWLEDGE: list[dict] = [
    {
        "content": (
            "Klarline Service ist ein fiktiver Demo-Kundenservice für CallMenu (support playbook). "
            "Wir nehmen Anliegen, FAQ und Rückrufwünsche am Telefon auf — ohne Fakten zu erfinden."
        ),
        "metadata": {"source": "website", "topic": "about"},
    },
    {
        "content": (
            "Erreichbarkeit Demo: Mo–Fr 8:00–18:00, Sa 9:00–13:00. "
            "Außerhalb: Anliegen auf Mail service@klarline-demo.example (Demo). "
            "Hotline Demo: 030 9988770."
        ),
        "metadata": {"source": "website", "topic": "hours"},
    },
    {
        "content": (
            "Rückruf-Policy: Wir notieren Name, beste Rufnummer, Anliegen und Wunsch-Zeitfenster "
            "(vormittags / nachmittags). Exakte Uhrzeiten nicht zusagen. "
            "Standard-Rückruf: innerhalb eines Werktags. Priorität nur bei echtem Ausfall/Dringlichkeit."
        ),
        "metadata": {"source": "website", "topic": "callback_policy"},
    },
    {
        "content": (
            "Bestellstatus und Tracking: Agent hat in der Demo KEIN Live-CRM. "
            "Niemals Status erfinden. Stattdessen: Bestellnummer notieren und Rückruf durch Team anbieten, "
            "oder auf Kundenportal verweisen (Demo-URL fiktiv: portal.klarline-demo.example)."
        ),
        "metadata": {"source": "website", "topic": "order_status"},
    },
    {
        "content": (
            "Retoure Demo: 14 Tage Widerruf bei ungeöffneter Ware, Rücksendeschein auf Anfrage per Mail. "
            "Beschädigte Lieferung: Fotos bereithalten, Ticket mit Bestellnummer. "
            "Gutschriften nur durch Fachteam — Agent sagt keine Beträge zu."
        ),
        "metadata": {"source": "website", "topic": "returns"},
    },
    {
        "content": (
            "Agent Sam: empathisch bei Ärger, strukturiert (Anliegen → Daten → Zusammenfassung). "
            "Tools: retrieve_rag, get_tenant_info, update_order/note als Ticket, confirm_order bei klarem Ja."
        ),
        "metadata": {"source": "rag_de", "topic": "agent"},
    },
]


def main() -> None:
    for candidate in (
        Path("/data/callmenu-local.json"),
        ROOT / "data" / "callmenu-local.json",
    ):
        if candidate.exists():
            ls.DB_PATH = candidate
            break

    print(f"DB_PATH={ls.DB_PATH}")
    tenant = ls.get_tenant_by_slug(TENANT_SLUG)
    if not tenant:
        tenant = ls.create_tenant(
            slug=TENANT_SLUG,
            name=NAME,
            website_url="http://localhost:3000/demo/klarline",
            phone="030 9988770",
            voice_config=VOICE,
            prompt_config=PROMPT,
        )
        print(f"Tenant angelegt: {tenant['id']}")
    else:
        print(f"Tenant vorhanden: {tenant['id']}")

    tid = tenant["id"]
    ls.update_tenant(
        tid,
        status="active",
        name=NAME,
        website_url="http://localhost:3000/demo/klarline",
        phone="030 9988770",
        brand_config=BRAND,
        voice_config={**(tenant.get("voice_config") or {}), **VOICE},
        prompt_config={**(tenant.get("prompt_config") or {}), **PROMPT},
        onboarding_progress={"step": "done", "percent": 100},
    )
    ls.upsert_menu_items(tid, MENU)
    ls.replace_rag_chunks(tid, source_prefix=None)
    menu_chunks = build_menu_rag_chunks(MENU)
    ls.add_rag_chunks(tid, menu_chunks)
    ls.add_rag_chunks(tid, KNOWLEDGE)
    ls.warm_menu_cache()
    print(f"Menu topics: {len(MENU)} | playbook=support")
    print(f"Demo: http://localhost:3000/demo/{TENANT_SLUG}")
    print("Fertig.")


if __name__ == "__main__":
    main()
