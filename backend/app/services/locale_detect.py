"""Detect tenant locale from website/country for voice + RAG."""
from __future__ import annotations

from app.services.booking_scraper import infer_booking_country

LOCALE_BY_COUNTRY: dict[str, dict] = {
    "tr": {
        "country": "tr",
        "primary_language": "tr",
        "supported_languages": ["tr", "de"],
        "language_label": "TR + DE",
    },
    "de": {
        "country": "de",
        "primary_language": "de",
        "supported_languages": ["de"],
        "language_label": "DE",
    },
    "at": {
        "country": "at",
        "primary_language": "de",
        "supported_languages": ["de"],
        "language_label": "DE",
    },
}

DEFAULT_LOCALE = {
    "country": "de",
    "primary_language": "de",
    "supported_languages": ["de"],
    "language_label": "DE",
}


def detect_locale_config(
    pages: list[dict],
    website_url: str,
    hotel_name: str = "",
) -> dict:
    country = infer_booking_country(pages, website_url, hotel_name)
    if country and country in LOCALE_BY_COUNTRY:
        return dict(LOCALE_BY_COUNTRY[country])
    return dict(DEFAULT_LOCALE)


def get_tenant_locale(tenant: dict) -> dict:
    lc = tenant.get("locale_config")
    if lc and lc.get("primary_language"):
        return lc
    return dict(DEFAULT_LOCALE)