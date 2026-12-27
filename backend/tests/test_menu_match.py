from app.services.menu_match import find_spoken_items

MENU = [
    {"name": "Pizza Margherita"},
    {"name": "Pizza Salami"},
    {"name": "Coca-Cola 0.33l"},
    {"name": "Coca-Cola Zero 0.33l"},
    {"name": "Fanta 0.33l"},
    {"name": "Tiramisu"},
]


def _names(text: str) -> list[str]:
    return [i["name"] for i in find_spoken_items(MENU, text)]


def test_pizza_margarita_and_cola_in_one_turn() -> None:
    names = _names("ja ich hätte gerne eine große Pizza Margarita und eine Cola bitte")
    assert "Pizza Margherita" in names
    assert "Coca-Cola 0.33l" in names
    assert "Pizza Salami" not in names
    assert "Coca-Cola Zero 0.33l" not in names


def test_generic_pizza_does_not_match_all() -> None:
    assert _names("ich hätte gerne eine Pizza") == []


def test_thunfisch_broetchen_is_not_pizza_tonno() -> None:
    menu = [
        {"name": "Pizza Tonno", "aliases": ["tonno", "thunfisch", "pizza thunfisch"]},
        {"name": "Pizza Margherita", "aliases": ["margherita", "margarita"]},
    ]
    from app.services.menu_match import find_spoken_items

    names = [i["name"] for i in find_spoken_items(menu, "und Pizzabroetchen mit Thunfisch bitte")]
    assert "Pizza Tonno" not in names
    assert [i["name"] for i in find_spoken_items(menu, "eine Pizza Thunfisch")] == ["Pizza Tonno"]


def test_cola_zero_requires_zero() -> None:
    assert _names("eine cola zero") == ["Coca-Cola Zero 0.33l"]


def test_plain_cola_is_not_zero() -> None:
    assert _names("eine cola bitte") == ["Coca-Cola 0.33l"]


def test_dessert_only() -> None:
    assert _names("ein Tiramisu bitte") == ["Tiramisu"]


def test_unmatched_pizzabroetchen() -> None:
    from app.services.menu_match import unmatched_food_phrase

    matched = find_spoken_items(
        MENU, "ja ich hätte gerne eine große Pizza Margarita zwei Thunfisch Pizzabrötchen und eine große Cola bitte"
    )
    leftover = unmatched_food_phrase(
        "ja ich hätte gerne eine große Pizza Margarita zwei Thunfisch Pizzabrötchen und eine große Cola bitte",
        matched,
    )
    assert "thunfisch" in leftover
    assert "pizza" in leftover or "brot" in leftover


def test_stt_misspellings_still_match() -> None:
    from sample_menu import SAMPLE_MENU
    from app.services.menu_match import find_spoken_items

    def names(text: str) -> list[str]:
        return [i["name"] for i in find_spoken_items(SAMPLE_MENU, text)]

    assert "Pizza Margherita" in names("pizza margerita")
    assert "Pizza Prosciutto" in names("Pizza Proschutto")
    assert "Pizza Funghi" in names("Pizza Fungi")
    assert "Pizza Tonno" in names("Pizza Tono")
    assert "Pizza Diavola" in names("Pizza Diabola")
    assert "Pizza Quattro Formaggi" in names("vier Käse Pizza")
    assert "Tiramisu" in names("tiramissu")
    assert "Panna Cotta" in names("Pannacotta")


def test_scharfe_pasta_is_arrabiata_not_diavola() -> None:
    from sample_menu import SAMPLE_MENU
    from app.services.menu_match import find_spoken_items

    names = [i["name"] for i in find_spoken_items(SAMPLE_MENU, "scharfe Pasta bitte")]
    assert "Pasta Arrabiata" in names
    assert "Pizza Diavola" not in names


def test_qty_zwei_before_item() -> None:
    from app.services.menu_match import find_spoken_items, quantities_for_matched

    matched = find_spoken_items(MENU, "zwei große Pizza Margarita bitte")
    qtys = quantities_for_matched("zwei große Pizza Margarita bitte", matched)
    assert matched and matched[0]["name"] == "Pizza Margherita"
    assert qtys == [2]


def test_cola_and_cola_zero_both_in_one_utterance() -> None:
    names = _names("eine Coca-Cola 0.33l und eine Coca-Cola Zero 0.33l bitte")
    assert "Coca-Cola 0.33l" in names
    assert "Coca-Cola Zero 0.33l" in names


def test_caprese_from_mozzarella_tomaten() -> None:
    from sample_menu import SAMPLE_MENU

    names = [i["name"] for i in find_spoken_items(SAMPLE_MENU, "mozzarella tomaten salat bitte")]
    assert "Insalata Caprese" in names


def test_repeat_user_turn() -> None:
    from app.services.menu_match import is_repeat_user_turn

    dialogue = [{"role": "user", "text": "eine Pizza Margherita bitte"}]
    assert is_repeat_user_turn(dialogue, "eine Pizza Margherita bitte")
    assert not is_repeat_user_turn(dialogue, "noch eine Pizza Margherita bitte")
    assert not is_repeat_user_turn([], "eine Pizza Margherita bitte")


def test_unmatched_slot_words_are_not_food() -> None:
    from app.services.menu_match import unmatched_food_phrase

    assert unmatched_food_phrase("ja stimmt das", []) == ""
    leftover = unmatched_food_phrase("selbst holen", [])
    assert "selbst" not in leftover
    assert "holen" not in leftover


def test_fillers_not_treated_as_dishes() -> None:
    from app.services.menu_match import unmatched_food_phrase

    leftover = unmatched_food_phrase(
        "ja vielleicht eine Pizza Salami",
        [{"name": "Pizza Salami"}],
    )
    assert leftover == ""
    leftover = unmatched_food_phrase("nein das wäre es danke schön", [])
    assert "ware" not in leftover
    assert leftover == ""


def test_liter_cola_is_size_mismatch_not_silent_0_33() -> None:
    from app.services.menu_match import (
        build_size_offer,
        parse_item_volume_ml,
        parse_requested_volume_ml,
        split_size_mismatch,
    )

    assert parse_requested_volume_ml("eine große Cola ein Liter bitte") == 1000
    assert parse_requested_volume_ml("eine Cola bitte") is None
    assert parse_item_volume_ml({"name": "Coca-Cola 0.33l"}) == 330
    ok, pending, req = split_size_mismatch(
        "eine große Cola ein Liter bitte",
        [{"name": "Coca-Cola 0.33l", "price": 2.8}],
    )
    assert req == 1000
    assert ok == []
    assert pending[0]["name"] == "Coca-Cola 0.33l"
    offer = build_size_offer(pending[0], 330, "eine große Cola ein Liter bitte")
    assert "null drei drei" in offer
    assert "okay" in offer.lower()
    assert "Cola" in offer


def test_grosse_cola_is_size_mismatch_not_silent_0_33() -> None:
    from app.services.menu_match import (
        build_size_offer,
        find_spoken_items,
        item_asked_large,
        split_size_mismatch,
    )
    from sample_menu import SAMPLE_MENU

    cola = next(i for i in SAMPLE_MENU if i["name"] == "Coca-Cola 0.33l")
    pizza = next(i for i in SAMPLE_MENU if i["name"] == "Pizza Margherita")
    assert item_asked_large("eine große Cola bitte", cola) is True
    assert item_asked_large("eine große Pizza Margarita und eine Cola bitte", cola) is False
    assert item_asked_large("eine große Pizza Margarita", pizza) is False
    matched = find_spoken_items(SAMPLE_MENU, "eine große Cola bitte")
    ok, pending, req = split_size_mismatch("eine große Cola bitte", matched)
    assert ok == []
    assert pending and pending[0]["name"] == "Coca-Cola 0.33l"
    assert req == 1000
    offer = build_size_offer(pending[0], 330, "eine große Cola bitte")
    assert "große" in offer
    assert "null drei drei" in offer
    assert "okay" in offer.lower()
    ok2, pending2, _ = split_size_mismatch(
        "eine große Pizza Margarita und eine Cola bitte",
        find_spoken_items(SAMPLE_MENU, "eine große Pizza Margarita und eine Cola bitte"),
    )
    assert any(i["name"] == "Coca-Cola 0.33l" for i in ok2)
    assert not any(i["name"] == "Coca-Cola 0.33l" for i in pending2)


def test_extract_replace_pair_statt_salami() -> None:
    from sample_menu import SAMPLE_MENU
    from app.services.menu_match import extract_replace_pair

    cart = [{"name": "Pizza Salami", "qty": 1, "price": 9.5}]
    pair = extract_replace_pair("statt Salami Margherita", SAMPLE_MENU, cart)
    assert pair is not None
    assert pair[0]["name"] == "Pizza Salami"
    assert pair[1]["name"] == "Pizza Margherita"
    assert extract_replace_pair("eine Pizza Salami bitte", SAMPLE_MENU, cart) is None


def test_food_like_unknown_vs_slot_words() -> None:
    from sample_menu import SAMPLE_MENU
    from app.services.menu_match import is_food_like_unknown

    assert is_food_like_unknown("thunfisch pizzabroetchen", SAMPLE_MENU)
    assert not is_food_like_unknown("mitliefern lassen", SAMPLE_MENU)
    assert not is_food_like_unknown("zum mitnehmen", SAMPLE_MENU)
    assert not is_food_like_unknown("vielleicht", SAMPLE_MENU)


def test_nudelgerichte_offers_pasta() -> None:
    from sample_menu import SAMPLE_MENU
    from app.services.menu_match import category_offer_reply

    text = category_offer_reply("ja habt ihr irgendwelche Nudelgerichte", SAMPLE_MENU)
    assert "Carbonara" in text
    assert "Bolognese" in text
    assert "nicht auf der Karte" not in text


def test_knowledge_question_still_detectable() -> None:
    """is_knowledge_question stays as a lightweight heuristic other callers
    may use; it no longer drives any reply-rejection/grounding gate."""
    from app.services.menu_match import is_knowledge_question

    assert is_knowledge_question("habt ihr irgendwelche Nudelgerichte")
    assert is_knowledge_question("was kostet die Margherita")
    assert not is_knowledge_question("eine Pizza Margherita bitte")
    assert not is_knowledge_question("Musterstraße 10")
    from app.services.menu_match import is_menu_inquiry

    assert is_menu_inquiry("habt ihr große Cola wie groß ist die")
    assert is_menu_inquiry("was kostet die")
    assert not is_menu_inquiry("ja eine Cola dazu")
    assert not is_menu_inquiry("eine Pizza Margherita bitte")


def test_unmatched_food_detected_without_parallel_match() -> None:
    """"was mit dem Pizzabrötchen" mentioned alone (no known item in the
    same turn) must still be recognised as an unknown item so voice.py can
    reject it explicitly instead of silently falling through."""
    from sample_menu import SAMPLE_MENU
    from app.services.menu_match import (
        find_spoken_items,
        is_food_like_unknown,
        unmatched_food_phrase,
    )

    text = "was mit dem pizzabroetchen"
    matched = find_spoken_items(SAMPLE_MENU, text)
    assert matched == []
    leftover = unmatched_food_phrase(text, matched)
    assert leftover
    assert is_food_like_unknown(leftover, SAMPLE_MENU)


def test_generic_smalltalk_is_not_flagged_as_unknown_food() -> None:
    """"hallo was los" must not be misdetected as an unknown menu item,
    otherwise it would get an incorrect "not on the menu" rejection instead
    of a normal conversational reply."""
    from sample_menu import SAMPLE_MENU
    from app.services.menu_match import (
        find_spoken_items,
        is_food_like_unknown,
        unmatched_food_phrase,
    )

    text = "hallo was los"
    matched = find_spoken_items(SAMPLE_MENU, text)
    leftover = unmatched_food_phrase(text, matched)
    assert not is_food_like_unknown(leftover, SAMPLE_MENU)
