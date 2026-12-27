"""Seed FORNO VOLT — fiktives Premium-Demo-Restaurant (LinkedIn / Video).

Modern Neapolitan · dark brand · voice agent Nico.
"""
from __future__ import annotations

import sys
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import local_store as ls  # noqa: E402
from app.services.menu_scraper import build_menu_rag_chunks  # noqa: E402

TENANT_SLUG = "forno-volt"
NAME = "Forno Volt"

# Dark / cinematic — looks great on phone video
BRAND = {
    "logo_url": "",  # text brand in UI; no third-party logo
    "favicon_url": "",
    "primary_color": "#E8B923",
    "accent_color": "#0A0A0A",
    "background_color": "#111111",
    "font_family": "ui-sans-serif, system-ui, sans-serif",
}

VOICE = {
    "voice_id": "leo",
    "provider": "xai",
    "preset": "friendly_waiter",
    "vad_silence_ms": 1800,
}

PROMPT = {
    "agent_name": "Nico",
    "preset": "professional",
    "temperature": 0.35,
    "business_type": "restaurant",
    "playbook": "order",
    "llm_provider": "xai",
    "llm_model": "grok-3-fast",
    "filler_phrases": [
        "Einen Moment bitte.",
        "Moment.",
        "Gerne.",
    ],
    "greeting_hint": (
        "STRICT ORDER MODE / Core Menu. Erster Satz: "
        "Guten Tag, hier ist der KI-Bestellagent von Forno Volt. Wie kann ich Ihnen helfen? "
        "Natuerliches Hochdeutsch, leicht zuegig, keine Floskeln (kein okay/alles klar-Kaskaden). "
        "Jeden Artikel bestaetigen; Sonderwuensche als note. "
        "Flow: Artikel -> Adresse -> Telefon falls noetig -> Zahlung bar/Karte/online -> "
        "Uebersicht mit Notes -> Confirm. Nur Karte, Off-Topic abweisen. "
        "Nach Bestellung: Kundenkartei (Name+Telefon+Notes). Stammkunde: Name + letzte Bestellung."
    ),
}

MENU: list[dict] = [
    # Pinsa / Pizza
    {"name": "Volt Margherita", "category": "Pizza", "price": 11.5, "description": "San-Marzano-Tomate, Fior di Latte, Basilikum, Olivenöl", "vegetarian": True, "aliases": ["margherita", "margarita", "klassiker", "volt margherita"]},
    {"name": "Nero Diavola", "category": "Pizza", "price": 14.5, "description": "Scharfe Salami, Honig, Chili-Öl, Mozzarella", "vegetarian": False, "aliases": ["diavola", "scharf", "salami pizza", "nero diavola", "spicy"]},
    {"name": "Trüffel Bianca", "category": "Pizza", "price": 16.9, "description": "Pizza Bianca, Trüffelcreme, Champignons, Parmesan", "vegetarian": True, "aliases": ["trüffel", "trueffel", "bianca", "truffle"]},
    {"name": "Volt Burrata", "category": "Pizza", "price": 15.5, "description": "Kirschtomaten, Burrata, Rucola, Balsamico", "vegetarian": True, "aliases": ["burrata", "burrata pizza"]},
    {"name": "Prosciutto Volt", "category": "Pizza", "price": 15.9, "description": "Parmaschinken, Rucola, Parmesan, Mozzarella", "vegetarian": False, "aliases": ["prosciutto", "parma", "schinken pizza", "parmaschinken"]},
    {"name": "Tonno Volt", "category": "Pizza", "price": 14.9, "description": "Thunfisch, rote Zwiebel, Kapern, Mozzarella", "vegetarian": False, "aliases": ["tonno", "thunfisch", "thunfisch pizza"]},
    {"name": "Funghi Volt", "category": "Pizza", "price": 13.5, "description": "Waldpilze, Knoblauch, Mozzarella, Petersilie", "vegetarian": True, "aliases": ["funghi", "pilze", "champignon", "pilz pizza"]},
    {"name": "Calzone Volt", "category": "Pizza", "price": 14.5, "description": "Gefüllt: Schinken, Champignons, Mozzarella, Ricotta", "vegetarian": False, "aliases": ["calzone", "gefüllte pizza", "calzone volt"]},
    {"name": "Vegan Green Volt", "category": "Pizza", "price": 14.5, "description": "Veganer Schmelz, Zucchini, Paprika, Rucola, Chili", "vegetarian": True, "aliases": ["vegan", "grüne pizza", "vegan pizza", "green volt"]},
    # Pasta
    {"name": "Spaghetti Aglio e Olio", "category": "Pasta", "price": 11.9, "description": "Knoblauch, Chili, Olivenöl, Petersilie", "vegetarian": True, "aliases": ["aglio", "aglio olio", "knoblauch pasta"]},
    {"name": "Penne Arrabbiata", "category": "Pasta", "price": 12.5, "description": "Scharfe Tomatensauce, Peperoncino", "vegetarian": True, "aliases": ["arrabbiata", "arrabiata", "scharfe pasta"]},
    {"name": "Tagliatelle al Tartufo", "category": "Pasta", "price": 16.5, "description": "Trüffel-Sahnesauce, Parmesan", "vegetarian": True, "aliases": ["tagliatelle", "trüffel pasta", "trueffel pasta"]},
    {"name": "Rigatoni Volt Beef", "category": "Pasta", "price": 15.9, "description": "Rinderhack-Ragù, Pecorino", "vegetarian": False, "aliases": ["rigatoni", "bolognese", "ragu", "ragù", "hackfleisch pasta"]},
    # Starters
    {"name": "Bruschetta Volt", "category": "Antipasti", "price": 7.5, "description": "Geröstetes Brot, Tomate, Basilikum, Knoblauch", "vegetarian": True, "aliases": ["bruschetta", "vorspeise"]},
    {"name": "Burrata Starter", "category": "Antipasti", "price": 9.5, "description": "Burrata, Kirschtomaten, Olivenöl, Brot", "vegetarian": True, "aliases": ["burrata vorspeise", "burrata starter"]},
    {"name": "Oliven & Nüsse", "category": "Antipasti", "price": 5.5, "description": "Marinierte Oliven, geröstete Nüsse", "vegetarian": True, "aliases": ["oliven", "nüsse", "snacks"]},
    # Salads
    {"name": "Insalata Volt", "category": "Salat", "price": 10.5, "description": "Blattsalat, Kirschtomaten, Parmesan, Pinienkerne", "vegetarian": True, "aliases": ["salat", "insalata", "grüner salat"]},
    {"name": "Caesar Pollo", "category": "Salat", "price": 13.5, "description": "Caesar, Hähnchen, Croutons, Parmesan", "vegetarian": False, "aliases": ["caesar", "hähnchen salat", "haehnchen salat", "chicken caesar"]},
    # Drinks
    {"name": "Hauslimonade Zitrone", "category": "Getränke", "price": 4.5, "description": "Frisch, leicht herb", "vegetarian": True, "aliases": ["limonade", "zitrone", "lemonade", "limo"]},
    {"name": "Cola 0,33l", "category": "Getränke", "price": 3.2, "description": "", "vegetarian": True, "aliases": ["cola", "coca cola", "colas", "eine cola", "große cola", "grosse cola"]},
    {"name": "Pizza Hawaii", "category": "Pizza", "price": 14.9, "description": "Schinken, Ananas, Mozzarella", "vegetarian": False, "aliases": ["hawaii", "hawaii pizza", "ananas pizza"]},
    {"name": "Still Wasser 0,5l", "category": "Getränke", "price": 2.8, "description": "", "vegetarian": True, "aliases": ["wasser", "still", "mineralwasser"]},
    {"name": "Spritz Volt", "category": "Getränke", "price": 7.5, "description": "Aperitivo-Style, alkoholfrei möglich auf Nachfrage", "vegetarian": True, "aliases": ["spritz", "aperol", "aperitivo"]},
    {"name": "Espresso", "category": "Getränke", "price": 2.5, "description": "", "vegetarian": True, "aliases": ["kaffee", "espresso", "coffee"]},
    # Dessert
    {"name": "Tiramisu Volt", "category": "Dessert", "price": 6.5, "description": "Hausgemacht, Kakao, Mascarpone", "vegetarian": True, "aliases": ["tiramisu", "dessert", "nachtisch"]},
    {"name": "Affogato", "category": "Dessert", "price": 5.5, "description": "Vanilleeis, heißer Espresso", "vegetarian": True, "aliases": ["affogato", "eis espresso"]},
    {"name": "Panna Cotta", "category": "Dessert", "price": 6.0, "description": "Mit Beeren-Coulis", "vegetarian": True, "aliases": ["panna cotta", "pannacotta"]},
]

KNOWLEDGE: list[dict] = [
    {
        "content": (
            "Forno Volt ist ein fiktives Demo-Restaurant für CallMenu-Videos und LinkedIn. "
            "Konzept: moderne Pizza-Küche, urban, abends und Liefer/Abholung. "
            "Slogan: Heat. Dough. Volt. — knuspriger Rand, starke Toppings, klare Telefon-Bestellung."
        ),
        "metadata": {"source": "website", "topic": "about"},
    },
    {
        "content": (
            "Öffnungszeiten Demo: Mo–Do 11:30–22:00, Fr–Sa 11:30–23:00, So 12:00–21:00. "
            "Adresse Demo: Voltstraße 12, 10115 Berlin. Telefon Demo: 030 12345678. "
            "Liefergebiet Demo: 3 km um den Laden, Liefergebühr 2,50 € ab 15 € Bestellwert frei."
        ),
        "metadata": {"source": "website", "topic": "hours_location"},
    },
    {
        "content": (
            "Pizza wird im Steinofen gebacken, ca. 8–12 Minuten. Teig 48h gereift. "
            "Halbe/Halbe möglich. Vegan Green Volt und Margherita als vegane Optionen (veganer Schmelz auf Wunsch). "
            "Allergene auf Nachfrage — keine Garantien erfinden, ehrlich nachfragen."
        ),
        "metadata": {"source": "website", "topic": "kitchen"},
    },
    {
        "content": (
            "Agent Nico: Duzen, maximal 1–2 Sätze, Bestellung strukturiert (Gericht, Menge, Soße/Extra, "
            "Abholung oder Lieferung, Name). Preise nur aus get_menu_item. "
            "Unbekanntes Gericht: einmal nachfragen, nichts raten."
        ),
        "metadata": {"source": "rag_de", "topic": "agent"},
    },
    {
        "content": (
            "Beliebte Combos für Demo-Sätze: Volt Margherita + Cola; Nero Diavola + Hauslimonade; "
            "Trüffel Bianca + Tiramisu; zwei Pizzen zur Abholung. "
            "Für Video: kurze, klare Bestelldialoge ohne monologisieren."
        ),
        "metadata": {"source": "website", "topic": "demo_lines"},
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
            website_url="http://localhost:3000/demo/forno-volt",
            phone="030 12345678",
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
        website_url="http://localhost:3000/demo/forno-volt",
        phone="030 12345678",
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

    # Demo-Stammkunden — preserve real callers (source=voice / any non-seed)
    db = ls._load()
    now = datetime.utcnow().isoformat()
    preserved = [
        c
        for c in db.get("customers", [])
        if c.get("tenant_id") == tid and c.get("source") != "seed"
    ]
    others = [c for c in db.get("customers", []) if c.get("tenant_id") != tid]

    def seed_customer(cid: str, name: str, phone: str, address: str) -> dict:
        return {
            "id": cid,
            "tenant_id": tid,
            "name": name,
            "phone": phone,
            "phone_normalized": ls.normalize_phone(phone),
            "address": address,
            "source": "seed",
            "created_at": now,
            "updated_at": now,
        }

    anna_id = str(uuid.uuid4())
    thomas_id = str(uuid.uuid4())
    marco_id = str(uuid.uuid4())
    seed_customers = [
        seed_customer(anna_id, "Anna Berger", "030 5551234", "Voltstraße 8, 10115 Berlin"),
        seed_customer(thomas_id, "Thomas Keller", "030 5559876", "Invalidenstraße 22, 10115 Berlin"),
        # From live web order test (was missing because seed wiped customers + phone missing at confirm)
        seed_customer(
            marco_id,
            "Marco Parola",
            "0212 3192",  # partial STT from last call; replace after real phone confirm
            "Musterstraße 12, 50667 Köln",
        ),
    ]
    # Do not overwrite preserved customers with same phone
    preserved_norms = {c.get("phone_normalized") for c in preserved}
    seed_customers = [
        c for c in seed_customers if c["phone_normalized"] not in preserved_norms
    ]
    db["customers"] = others + preserved + seed_customers

    # Refresh seed-only demo order for Anna; keep voice orders
    db["orders"] = [
        o
        for o in db.get("orders", [])
        if not (o.get("tenant_id") == tid and o.get("source") == "seed")
    ]
    db["orders"].append(
        {
            "id": str(uuid.uuid4()),
            "tenant_id": tid,
            "customer_id": anna_id,
            "customer_name": "Anna Berger",
            "customer_phone": "030 5551234",
            "type": "delivery",
            "items": [
                {
                    "name": "Nero Diavola",
                    "price": 14.5,
                    "qty": 1,
                    "note": "extra scharf",
                },
                {"name": "Cola 0,33l", "price": 3.2, "qty": 1, "note": ""},
            ],
            "note": "",
            "payment_method": "bar",
            "subtotal": 17.7,
            "total": 17.7,
            "status": "geliefert",
            "source": "seed",
            "created_at": now,
        }
    )
    # Seed order history for Marco Parola so card shows last order
    db["orders"].append(
        {
            "id": str(uuid.uuid4()),
            "tenant_id": tid,
            "customer_id": marco_id,
            "customer_name": "Marco Parola",
            "customer_phone": "0212 3192",
            "type": "delivery",
            "items": [
                {"name": "Trüffel Bianca", "price": 16.9, "qty": 1, "note": ""},
                {"name": "Cola 0,33l", "price": 3.2, "qty": 5, "note": ""},
                {"name": "Bruschetta Volt", "price": 7.5, "qty": 1, "note": ""},
            ],
            "note": "Nachgespielt aus Web-Demo (Telefon nachträglich / Bestellung war unvollständig bestätigt)",
            "payment_method": "bar",
            "subtotal": 40.4,
            "total": 40.4,
            "status": "neu",
            "source": "seed",
            "created_at": now,
        }
    )
    ls._save(db)

    print(f"Menu: {len(MENU)} | RAG: {len(menu_chunks)}+{len(KNOWLEDGE)}")
    print(
        f"Stammkunden seed: Anna, Thomas, Marco Parola | preserved real callers: {len(preserved)}"
    )
    print(f"Local:  http://localhost:3000/demo/{TENANT_SLUG}")
    print(f"Prod:   http://localhost:3000/demo/{TENANT_SLUG}")
    print("Fertig.")


if __name__ == "__main__":
    main()
