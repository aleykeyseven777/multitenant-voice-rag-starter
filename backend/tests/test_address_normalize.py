from app.services.address_normalize import geo_from_nominatim_hit, select_photon_hit, _clean_spoken_address


def test_photon_keeps_hit_without_postcode() -> None:
    hits = [
        {"street": "Musterstraße", "housenumber": "10", "postcode": "", "city": "Köln"},
        {"street": "Musterstraße", "housenumber": "1", "postcode": "50672", "city": "Köln"},
    ]
    got = select_photon_hit(hits, want_plz="50667")
    assert got is not None
    assert got["city"] == "Köln"
    assert got["housenumber"] == "10"


def test_photon_prefers_matching_plz() -> None:
    hits = [
        {"street": "Musterstraße", "housenumber": "1", "postcode": "50672", "city": "Köln"},
        {"street": "Musterstraße", "housenumber": "10", "postcode": "50667", "city": "Köln"},
    ]
    got = select_photon_hit(hits, want_plz="50667")
    assert got["postcode"] == "50667"
    assert got["housenumber"] == "10"


def test_photon_rejects_only_wrong_plz() -> None:
    hits = [
        {"street": "Beispielstraße", "housenumber": "10", "postcode": "50672", "city": "Köln"},
    ]
    assert select_photon_hit(hits, want_plz="50667") is None


def test_clean_spoken_extracts_city_plz() -> None:
    cleaned, hn, plz, city = _clean_spoken_address("Musterstraße 10 in 50667 Köln")
    assert hn.strip() == "10"
    assert plz == "50667"
    assert city.lower() == "köln"
    assert "Muster" in cleaned


def test_nominatim_hit_maps_road_and_plz() -> None:
    geo = geo_from_nominatim_hit(
        {
            "address": {
                "road": "Musterstraße",
                "house_number": "10",
                "postcode": "50667",
                "city": "Köln",
            }
        }
    )
    assert geo is not None
    assert geo["street"] == "Musterstraße"
    assert geo["housenumber"] == "10"
    assert geo["postcode"] == "50667"
