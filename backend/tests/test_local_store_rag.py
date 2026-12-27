"""Regression tests for the JSON-store RAG path: the menu must be
consolidated into search_rag() results, not only separately-ingested
rag_chunks (this was the gap that let the JSON/production path answer
menu-availability questions worse than the DB path)."""
from app import local_store as ls

TENANT = "tenant-rag-test"


def _seed(monkeypatch) -> None:
    monkeypatch.setitem(
        ls._menu_cache,
        TENANT,
        [
            {"name": "Pizza Margherita", "price": 8.5, "description": "Tomate, Mozzarella"},
            {"name": "Coca-Cola 0.33l", "price": 3.0, "description": ""},
        ],
    )
    monkeypatch.setattr(
        ls,
        "_load",
        lambda: {
            "rag_chunks": [
                {
                    "tenant_id": TENANT,
                    "content": "Wir haben von Montag bis Sonntag von 11 bis 22 Uhr geöffnet.",
                    "source": "faq",
                    "metadata": {},
                }
            ]
        },
    )


def test_search_rag_includes_menu_hit_for_price_question(monkeypatch) -> None:
    _seed(monkeypatch)
    hits = ls.search_rag(TENANT, "was kostet die Margherita")
    assert any(h["source"] == "menu" and "Margherita" in h["content"] for h in hits)


def test_search_rag_still_returns_faq_chunks(monkeypatch) -> None:
    _seed(monkeypatch)
    hits = ls.search_rag(TENANT, "wann habt ihr geöffnet")
    assert any(h["source"] == "faq" and "geöffnet" in h["content"] for h in hits)


def test_search_rag_menu_hits_prioritised_over_chunks(monkeypatch) -> None:
    _seed(monkeypatch)
    hits = ls.search_rag(TENANT, "was kostet die Margherita", limit=1)
    assert len(hits) == 1
    assert hits[0]["source"] == "menu"
