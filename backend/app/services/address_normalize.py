"""Universal real-time German address verification and normalization using Google Maps Geocoding and OpenStreetMap/Photon."""
from __future__ import annotations

import json
import logging
import re
import urllib.parse
import urllib.request

from app.config import settings

logger = logging.getLogger(__name__)

# In-memory cache for ultra-fast zero-latency repeat lookups
_GEOCODE_CACHE: dict[str, tuple[str, str | None, bool]] = {}


def _clean_spoken_address(raw: str) -> tuple[str, str, str, str]:
    """
    Extract components from arbitrary spoken address string.
    Returns: (cleaned_query, raw_housenumber, raw_plz, raw_city)
    """
    text = (raw or "").strip()
    # Remove filler words from speech
    text = re.sub(r"^(die\s+)?(adresse\s+ist\s+|lieferung\s+an\s+|meine\s+adresse\s+ist\s+)", "", text, flags=re.I)
    text = re.sub(r"\b(in\s+der|in\s+dem|bei|im|in)\b", " ", text, flags=re.I)
    
    # Extract postal code (5 digits)
    plz_match = re.search(r"\b(\d{5})\b", text)
    plz = plz_match.group(1) if plz_match else ""
    
    # Extract house number (number + optional letter, e.g. 10, 10a, 4b)
    hn_match = re.search(r"\b(\d+\s*[a-zA-Z]?)\b", text)
    hn = hn_match.group(1) if hn_match else ""

    city = ""
    if plz_match:
        after = text[plz_match.end() :].strip(" ,")
        cm = re.match(r"([A-Za-zÄÖÜäöüß\-]+(?:\s+[A-Za-zÄÖÜäöüß\-]+)?)", after)
        if cm:
            city = cm.group(1).strip()
    
    cleaned = re.sub(r"\s+", " ", text).strip()
    return cleaned, hn, plz, city


def _query_google_geocoding(query: str, api_key: str) -> dict | None:
    """Query official Google Maps Geocoding API with 1.2s timeout."""
    try:
        params = urllib.parse.urlencode({
            "address": query,
            "components": "country:DE",
            "key": api_key,
            "language": "de",
        })
        url = f"https://maps.googleapis.com/maps/api/geocode/json?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": "CallMenu/1.0"})
        with urllib.request.urlopen(req, timeout=1.2) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("status") == "OK" and data.get("results"):
                res = data["results"][0]
                street = ""
                housenumber = ""
                postcode = ""
                city = ""
                location_type = res.get("geometry", {}).get("location_type", "")
                
                for comp in res.get("address_components", []):
                    types = comp.get("types", [])
                    if "route" in types:
                        street = comp.get("long_name", "")
                    elif "street_number" in types:
                        housenumber = comp.get("long_name", "")
                    elif "postal_code" in types:
                        postcode = comp.get("long_name", "")
                    elif "locality" in types:
                        city = comp.get("long_name", "")
                    elif "sublocality" in types and not city:
                        city = comp.get("long_name", "")
                
                if street or city:
                    return {
                        "street": street,
                        "housenumber": housenumber,
                        "postcode": postcode,
                        "city": city,
                        "formatted": res.get("formatted_address", ""),
                        "exact": location_type in ("ROOFTOP", "RANGE_INTERPOLATED"),
                        "found": True,
                    }
    except Exception as e:
        logger.warning("Google Geocoding error for '%s': %s", query, e)
    return None


def _photon_feature(props: dict) -> dict:
    street = props.get("street") or props.get("name", "")
    housenumber = props.get("housenumber", "")
    postcode = props.get("postcode", "")
    city = props.get("city") or props.get("town") or props.get("locality") or props.get("state", "")
    return {
        "street": street,
        "housenumber": housenumber,
        "postcode": postcode,
        "city": city,
        "found": True,
    }


def geo_from_nominatim_hit(hit: dict) -> dict | None:
    addr = hit.get("address") or {}
    street = (addr.get("road") or addr.get("pedestrian") or addr.get("residential") or "").strip()
    housenumber = (addr.get("house_number") or "").strip()
    postcode = (addr.get("postcode") or "").strip()
    city = (
        addr.get("city") or addr.get("town") or addr.get("village") or addr.get("municipality") or ""
    ).strip()
    if not street:
        return None
    return {
        "street": street,
        "housenumber": housenumber,
        "postcode": postcode,
        "city": city,
        "found": True,
        "exact": bool(housenumber),
    }


def _query_nominatim(street_line: str, plz: str = "", city: str = "") -> dict | None:
    """Structured OSM Nominatim — rooftop-ish when house number + PLZ match."""
    street_line = (street_line or "").strip()
    if not street_line:
        return None
    try:
        params = {
            "format": "json",
            "addressdetails": 1,
            "limit": 3,
            "countrycodes": "de",
        }
        if plz or city:
            params["street"] = street_line
            if city:
                params["city"] = city
            if plz:
                params["postalcode"] = plz
        else:
            params["q"] = street_line
        url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": "VoiceRAG-Starter/1.0 (demo@example.com)"})
        with urllib.request.urlopen(req, timeout=1.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if not isinstance(data, list):
            return None
        parsed = [geo_from_nominatim_hit(h) for h in data]
        parsed = [p for p in parsed if p]
        return select_photon_hit(parsed, want_plz=plz)
    except Exception as e:
        logger.warning("Nominatim error for '%s': %s", street_line, e)
    return None


def _query_photon_geocoding(query: str, want_plz: str = "") -> dict | None:
    """Query Photon (OpenStreetMap); prefer a hit that matches the spoken PLZ."""
    try:
        q_clean = re.sub(r"[,\-]", " ", query)
        q_clean = re.sub(r"\s+", " ", q_clean).strip()
        encoded = urllib.parse.quote(q_clean)
        url = f"https://photon.komoot.io/api/?q={encoded}&limit=5&lang=de"
        req = urllib.request.Request(url, headers={"User-Agent": "VoiceRAG-Starter/1.0 (contact: demo@example.com)"})
        with urllib.request.urlopen(req, timeout=0.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            features = data.get("features", [])
            parsed = [_photon_feature(f.get("properties") or {}) for f in features]
            return select_photon_hit(parsed, want_plz=want_plz)
    except Exception as e:
        logger.warning("Photon Geocoding error for '%s': %s", query, e)
        return {"_timeout": True}
    return None


def select_photon_hit(parsed: list[dict], want_plz: str = "") -> dict | None:
    """Prefer PLZ match; keep OSM hits that omit postcode; reject only hard PLZ mismatch."""
    hits = [p for p in parsed if (p.get("street") or "").strip()]
    if not hits:
        return None
    if not want_plz:
        return hits[0]
    plz_hits = [p for p in hits if (p.get("postcode") or "") == want_plz]
    if plz_hits:
        return plz_hits[0]
    maybe = [p for p in hits if not (p.get("postcode") or "")]
    return maybe[0] if maybe else None


def verify_and_suggest_address(
    address: str,
    *,
    city_hint: str = "",
    tenant_slug: str = "",
) -> tuple[str, str | None, bool]:
    """
    Universal verification for any German address.
    Returns: (raw_address, suggested_address_or_none, is_verified_valid)
    """
    raw = (address or "").strip()
    if not raw:
        return raw, None, False

    cache_key = f"{city_hint}:{raw.lower()}"
    if cache_key in _GEOCODE_CACHE:
        return _GEOCODE_CACHE[cache_key]

    cleaned_query, raw_hn, raw_plz, raw_city = _clean_spoken_address(raw)
    city = raw_city or city_hint
    
    # 1) Google Geocoding if key (ROOFTOP / interpolated = echte Adresse)
    geo: dict | None = None
    if settings.google_maps_api_key:
        geo = _query_google_geocoding(cleaned_query, settings.google_maps_api_key)
        if not geo and city:
            geo = _query_google_geocoding(f"{cleaned_query} {city}", settings.google_maps_api_key)
        if geo and raw_plz and geo.get("postcode") and geo.get("postcode") != raw_plz:
            geo = None

    # 2) Nominatim structured (Straße + Hausnr + PLZ + Stadt)
    if not geo:
        street_line = cleaned_query
        if raw_plz:
            street_line = re.sub(rf"\b{re.escape(raw_plz)}\b", "", street_line)
        if city:
            street_line = re.sub(rf"\b{re.escape(city)}\b", "", street_line, flags=re.I)
        street_line = re.sub(r"\s+", " ", street_line).strip(" ,")
        geo = _query_nominatim(street_line or cleaned_query, plz=raw_plz, city=city)

    # 3) Photon free-text
    if not geo:
        geo = _query_photon_geocoding(cleaned_query, want_plz=raw_plz)
        if geo and geo.get("_timeout"):
            geo = None
        else:
            if not geo and raw_plz:
                without_plz = re.sub(rf"\b{re.escape(raw_plz)}\b", "", cleaned_query)
                without_plz = re.sub(r"\s+", " ", without_plz).strip()
                if without_plz and without_plz != cleaned_query:
                    geo = _query_photon_geocoding(without_plz, want_plz=raw_plz)
            if not geo and city and city.lower() not in cleaned_query.lower():
                geo = _query_photon_geocoding(f"{cleaned_query} {city}", want_plz=raw_plz)

    if geo and geo.get("street"):
        street = geo.get("street", "").strip()
        housenumber = geo.get("housenumber", "").strip() or raw_hn
        postcode = geo.get("postcode", "").strip() or raw_plz
        city = geo.get("city", "").strip() or raw_city or city_hint

        addr_part = f"{street} {housenumber}".strip() if housenumber else street
        city_part = f"{postcode} {city}".strip() if postcode else city
        suggested = f"{addr_part}, {city_part}".strip(", ") if city_part else addr_part

        # Check if raw matches normalized suggestion
        norm_raw = re.sub(r"[\s,.-]+", " ", raw.lower()).strip()
        norm_sug = re.sub(r"[\s,.-]+", " ", suggested.lower()).strip()

        if norm_raw == norm_sug:
            res = (raw, None, True)
        else:
            res = (raw, suggested, True)
        _GEOCODE_CACHE[cache_key] = res
        return res

    # Kein Geocoder-Treffer = nicht verifiziert (nicht so tun als existierte sie).
    res = (raw, None, False)
    _GEOCODE_CACHE[cache_key] = res
    return res


def suggest_delivery_address(
    address: str,
    *,
    city_hint: str = "Köln",
    tenant_slug: str = "",
) -> tuple[str, str | None]:
    """Compatibility wrapper returning (raw, suggested_or_none)."""
    raw, suggested, _ = verify_and_suggest_address(
        address,
        city_hint=city_hint,
        tenant_slug=tenant_slug,
    )
    return raw, suggested


def normalize_delivery_address(address: str, city_hint: str = "Köln") -> str:
    raw, suggested = suggest_delivery_address(address, city_hint=city_hint)
    return suggested or raw