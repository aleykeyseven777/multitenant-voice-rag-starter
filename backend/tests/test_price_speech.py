import pytest

from app.services.price_speech import (
    format_digits_for_speech,
    format_order_number_for_speech,
    format_price_for_speech,
    format_volume_for_speech,
    speech_hint_for_total,
    speechify_text,
    totals_with_speech,
)


@pytest.mark.parametrize(
    "amount,expected",
    [
        (15.5, "fünfzehn Euro fünfzig"),
        (12.0, "zwölf Euro"),
        (12.00, "zwölf Euro"),
        (0.99, "neunundneunzig Cent"),
        (1.0, "ein Euro"),
        (24.50, "vierundzwanzig Euro fünfzig"),
        (100.00, "einhundert Euro"),
        (139.50, "einhundertneununddreißig Euro fünfzig"),
    ],
)
def test_format_price_for_speech(amount: float, expected: str) -> None:
    assert format_price_for_speech(amount) == expected


def test_totals_with_speech() -> None:
    t = totals_with_speech(15.5)
    assert t["total"] == 15.5
    assert t["totalSpeech"] == "fünfzehn Euro fünfzig"


def test_speech_hint_contains_speech_form() -> None:
    hint = speech_hint_for_total(12.0)
    assert "zwölf Euro" in hint
    assert "Komma" in hint


def test_order_number_spoken_digit_by_digit() -> None:
    assert format_order_number_for_speech("2455") == "zwei vier fünf fünf"
    assert format_order_number_for_speech(1007) == "eins null null sieben"
    assert "tausend" not in format_order_number_for_speech("2455")


def test_plz_and_volume_digit_by_digit() -> None:
    assert format_digits_for_speech("50667") == "fünf null sechs sechs sieben"
    assert "tausend" not in format_digits_for_speech("50667")
    assert format_volume_for_speech(330) == "null drei drei Liter"
    assert format_volume_for_speech(500) == "null fünf Liter"
    assert format_volume_for_speech(1000) == "ein Liter"
    text = speechify_text("Cola 0.33l nach Musterstraße 10 in 50667 Köln, Nummer 2455")
    assert "null drei drei Liter" in text
    assert "fünf null sechs sechs sieben" in text
    assert "zwei vier fünf fünf" in text
    assert "Komma" not in text
    assert "50667" not in text
    assert "0.33" not in text
    assert "2455" not in text
    assert "dreiunddreißig" not in text.lower()
    assert "Musterstraße 10" in text
    assert "tausend" not in speechify_text("Postleitzahl 50667")
    assert "null drei drei" in speechify_text("nur 0,33")