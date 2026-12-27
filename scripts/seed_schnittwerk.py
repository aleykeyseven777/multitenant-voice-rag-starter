"""Seed SCHNITTWERK — fiktiver Friseur/Salon (booking playbook demo)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import local_store as ls  # noqa: E402
from app.services.menu_scraper import build_menu_rag_chunks  # noqa: E402

TENANT_SLUG = "schnittwerk"
NAME = "Schnittwerk"

BRAND = {
    "logo_url": "",
    "favicon_url": "",
    "primary_color": "#2D6A4F",
    "accent_color": "#1B4332",
    "background_color": "#F8FAF9",
    "font_family": "ui-sans-serif, system-ui, sans-serif",
}

VOICE = {
    "voice_id": "eve",
    "provider": "xai",
    "preset": "professional",
    "vad_silence_ms": 1800,
}

PROMPT = {
    "agent_name": "Lara",
    "preset": "professional",
    "temperature": 0.42,
    "business_type": "salon",
    "playbook": "booking",
    "llm_provider": "xai",
    "llm_model": "grok-3-fast",
    "greeting_hint": (
        "Schnittwerk — moderner Friseursalon. Du bist Lara: freundlich, klar, Siezen. "
        "Termine vormerken, Preise aus dem Leistungskatalog, keine freien Kalender-Slots erfinden."
    ),
}

# Services as catalog (menu_items)
MENU: list[dict] = [
    {"name": "Damenschnitt", "category": "Haarschnitt", "price": 48.0, "description": "Waschen, Schneiden, Föhnen · ca. 45–60 Min", "vegetarian": True, "aliases": ["damen schnitt", "haarschnitt dame", "schneiden dame"]},
    {"name": "Herrenschnitt", "category": "Haarschnitt", "price": 32.0, "description": "Waschen, Schneiden, Styling · ca. 30 Min", "vegetarian": True, "aliases": ["herren schnitt", "haarschnitt herr", "männer schnitt", "maenner schnitt"]},
    {"name": "Kinderhaarschnitt", "category": "Haarschnitt", "price": 22.0, "description": "bis 12 Jahre · ca. 25 Min", "vegetarian": True, "aliases": ["kinder schnitt", "kind haare"]},
    {"name": "Pony schneiden", "category": "Haarschnitt", "price": 12.0, "description": "nur Pony · ca. 10 Min", "vegetarian": True, "aliases": ["pony", "pony schnitt"]},
    {"name": "Farbe Ansatz", "category": "Farbe", "price": 65.0, "description": "Ansatz färben · ab ca. 60 Min", "vegetarian": True, "aliases": ["ansatz", "ansatzfarbe", "färben ansatz", "faerben"]},
    {"name": "Farbe komplett", "category": "Farbe", "price": 95.0, "description": "Komplettfärbung · ab ca. 90 Min", "vegetarian": True, "aliases": ["komplettfarbe", "haare färben", "coloration"]},
    {"name": "Strähnen", "category": "Farbe", "price": 110.0, "description": "Foil/Balayage light · ab ca. 120 Min", "vegetarian": True, "aliases": ["strähnen", "straehnen", "balayage", "highlights"]},
    {"name": "Tönung", "category": "Farbe", "price": 45.0, "description": "Glanz-Tönung · ca. 40 Min", "vegetarian": True, "aliases": ["tönung", "toenung"]},
    {"name": "Blow Dry", "category": "Styling", "price": 28.0, "description": "Föhnen & Styling · ca. 30 Min", "vegetarian": True, "aliases": ["föhnfrisur", "foehn", "blowdry", "styling"]},
    {"name": "Hochsteckfrisur", "category": "Styling", "price": 55.0, "description": "Anlass-Styling · ab ca. 45 Min", "vegetarian": True, "aliases": ["hochstecken", "brautfrisur", "anlass"]},
    {"name": "Bart trimmen", "category": "Bart", "price": 18.0, "description": "Konturen & Pflege · ca. 15 Min", "vegetarian": True, "aliases": ["bart", "bart schnitt", "barba"]},
    {"name": "Herren komplett", "category": "Pakete", "price": 42.0, "description": "Schnitt + Bart · ca. 40 Min", "vegetarian": True, "aliases": ["herren paket", "schnitt und bart"]},
]

KNOWLEDGE: list[dict] = [
    {
        "content": (
            "Schnittwerk ist ein fiktiver Demo-Friseursalon für CallMenu (booking playbook). "
            "Slogan: Schnitt. Klar. Punkt. Urbaner Salon, fair transparante Preise."
        ),
        "metadata": {"source": "website", "topic": "about"},
    },
    {
        "content": (
            "Öffnungszeiten Demo: Di–Fr 9:00–19:00, Sa 9:00–16:00, Mo + So geschlossen. "
            "Adresse Demo: Scherenweg 7, 50667 Köln. Telefon Demo: 0221 5550123. "
            "Parken: Parkhaus am Dom, 5 Gehminuten."
        ),
        "metadata": {"source": "website", "topic": "hours"},
    },
    {
        "content": (
            "Termine: Agent nimmt Vormerkung auf (Leistung, Wunschzeit, Name, Telefon). "
            "Endgültige Bestätigung durch das Team — keine erfundenen freien Kalenderplätze. "
            "Absage bis 24h vorher kostenfrei (Demo-Policy)."
        ),
        "metadata": {"source": "website", "topic": "booking_policy"},
    },
    {
        "content": (
            "Team Demo: Lara (Telefon/Empfang), Mira (Farbe), Jonas (Herren/Bart). "
            "Neukunden: bitte 5 Min früher. Karte und bar."
        ),
        "metadata": {"source": "rag_de", "topic": "team"},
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
            website_url="http://localhost:3000/demo/schnittwerk",
            phone="0221 5550123",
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
        website_url="http://localhost:3000/demo/schnittwerk",
        phone="0221 5550123",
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
    print(f"Menu: {len(MENU)} services | playbook=booking")
    print(f"Demo: http://localhost:3000/demo/{TENANT_SLUG}")
    print("Fertig.")


if __name__ == "__main__":
    main()
