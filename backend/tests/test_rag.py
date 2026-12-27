"""Hybrid RAG retrieve + prompt grounding. No live Gemini."""
from app.agents.prompts import build_marco_turn_prompt
from app.services.rag import (
    cosine_similarity,
    format_rag_context,
    hybrid_retrieve,
    merge_rag_hits,
)


MENU = [
    {"name": "Pizza Margherita", "price": 8.5, "description": "Tomate, Mozzarella"},
]


def test_cosine_identical_is_one() -> None:
    v = [0.2, 0.5, 0.8]
    assert abs(cosine_similarity(v, v) - 1.0) < 1e-9


def test_hybrid_retrieve_keyword_faq() -> None:
    chunks = [
        {
            "content": "Wir haben von Montag bis Sonntag von 11 bis 22 Uhr geöffnet.",
            "source": "faq",
        }
    ]
    hits = hybrid_retrieve("wann habt ihr geöffnet", chunks, menu_items=[], query_emb=None)
    assert any(h["source"] == "faq" and "geöffnet" in h["content"] for h in hits)


def test_hybrid_retrieve_cosine_ranks_semantic() -> None:
    query_emb = [1.0, 0.0, 0.0]
    chunks = [
        {"content": "Öffnungszeiten 11-22 Uhr", "source": "faq", "embedding": [0.0, 1.0, 0.0]},
        {
            "content": "Alle Pizzen auf Wunsch glutenfrei oder mit veganem Käse.",
            "source": "website",
            "embedding": [0.99, 0.01, 0.0],
        },
    ]
    hits = hybrid_retrieve("habt ihr glutenfreie Pizza", chunks, [], query_emb, limit=2)
    assert hits
    assert "glutenfrei" in hits[0]["content"]
    assert hits[0]["score"] >= 0.72


def test_hybrid_retrieve_merges_menu_and_faq() -> None:
    chunks = [
        {
            "content": "Lieferzeit ca. 30 Minuten. Mindestbestellwert 15 Euro.",
            "source": "website",
        }
    ]
    hits = hybrid_retrieve(
        "was kostet die Margherita, wie ist der Mindestbestellwert",
        chunks,
        MENU,
    )
    sources = {h["source"] for h in hits}
    assert "menu" in sources
    assert "website" in sources
    assert any("Margherita" in h["content"] for h in hits)


def test_merge_does_not_drop_faq_when_menu_hits() -> None:
    merged = merge_rag_hits(
        [{"content": "Pizza Margherita, 8.50 Euro", "source": "menu", "score": 1.0}],
        [],
        [{"content": "Täglich 11:30 bis 22:30 Uhr.", "source": "website", "score": 0.4}],
        limit=8,
    )
    assert [h["source"] for h in merged] == ["menu", "website"]


def test_format_rag_context_joins_content() -> None:
    text = format_rag_context(
        [
            {"content": "Lieferzeit ca. 30 Minuten."},
            {"content": "Mindestbestellwert 15 Euro."},
        ]
    )
    assert "Lieferzeit ca. 30 Minuten." in text
    assert "Mindestbestellwert 15 Euro." in text


def test_format_rag_context_legacy_menu_dict() -> None:
    text = format_rag_context(
        [{"type": "menu", "item": {"name": "Pizza Margherita", "price": 8.5, "description": ""}}]
    )
    assert "Margherita" in text
    assert "8.50" in text


def test_marco_prompt_grounds_rag_block() -> None:
    p = build_marco_turn_prompt(
        tenant_name="Forno Volt",
        catalog="- Pizza Margherita",
        cart_summary="noch leer",
        total_speech="",
        last_assistant="",
        next_q="Was darf ich dir bringen?",
        rag_context="Lieferzeit ca. 30 Minuten. Alle Pizzen auf Wunsch glutenfrei.",
    )
    assert "Lieferzeit ca. 30 Minuten" in p
    assert "glutenfrei" in p
    assert "NUR aus dem Wissen-Block" in p
