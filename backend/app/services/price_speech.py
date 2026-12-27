"""Format EUR amounts for German voice output (no digits, no Komma/Punkt)."""
from __future__ import annotations

import re

_ONES = (
    "null",
    "ein",
    "zwei",
    "drei",
    "vier",
    "fünf",
    "sechs",
    "sieben",
    "acht",
    "neun",
    "zehn",
    "elf",
    "zwölf",
    "dreizehn",
    "vierzehn",
    "fünfzehn",
    "sechzehn",
    "siebzehn",
    "achtzehn",
    "neunzehn",
)
_TENS = (
    "",
    "",
    "zwanzig",
    "dreißig",
    "vierzig",
    "fünfzig",
    "sechzig",
    "siebzig",
    "achtzig",
    "neunzig",
)


def _int_to_words(n: int) -> str:
    if n < 0:
        raise ValueError("negative amounts not supported")
    if n < 20:
        return _ONES[n]
    if n < 100:
        ones = n % 10
        tens = n // 10
        if ones == 0:
            return _TENS[tens]
        if ones == 1:
            return f"einund{_TENS[tens]}"
        return f"{_ONES[ones]}und{_TENS[tens]}"
    if n < 1000:
        hundreds = n // 100
        rest = n % 100
        if hundreds == 1:
            head = "einhundert"
        else:
            head = f"{_ONES[hundreds]}hundert"
        if rest == 0:
            return head
        return f"{head}{_int_to_words(rest)}"
    if n < 1_000_000:
        thousands = n // 1000
        rest = n % 1000
        if thousands == 1:
            head = "eintausend"
        else:
            head = f"{_int_to_words(thousands)}tausend"
        if rest == 0:
            return head
        return f"{head}{_int_to_words(rest)}"
    raise ValueError(f"amount too large for speech: {n}")


def _euro_part(euros: int) -> str:
    if euros == 1:
        return "ein Euro"
    return f"{_int_to_words(euros)} Euro"


def _cent_part(cents: int) -> str:
    if cents == 1:
        return "ein Cent"
    return f"{_int_to_words(cents)} Cent"


_DIGIT_WORDS = (
    "null",
    "eins",
    "zwei",
    "drei",
    "vier",
    "fünf",
    "sechs",
    "sieben",
    "acht",
    "neun",
)


def format_digits_for_speech(number: str | int) -> str:
    """50667 -> 'fünf null sechs sechs sieben'. Never 'fünfzigtausend…'."""
    digits = "".join(ch for ch in str(number) if ch.isdigit())
    if not digits:
        return ""
    return " ".join(_DIGIT_WORDS[int(d)] for d in digits)


def format_order_number_for_speech(number: str | int) -> str:
    """2455 -> 'zwei vier fünf fünf' so TTS does not say 'zweitausend…'."""
    return format_digits_for_speech(number)


def format_volume_for_speech(ml: int) -> str:
    """330 -> 'null drei drei Liter'; 500 -> 'null fünf Liter'; 1000 -> 'ein Liter'."""
    if ml <= 0:
        return ""
    if ml >= 1000 and ml % 1000 == 0:
        n = ml // 1000
        if n == 1:
            return "ein Liter"
        return f"{_int_to_words(n)} Liter"
    if ml % 100 == 0:
        tenths = ml // 100
        return f"null {_DIGIT_WORDS[tenths]} Liter"
    frac = f"{round(ml / 10):02d}"
    return "null " + " ".join(_DIGIT_WORDS[int(d)] for d in frac) + " Liter"


def speechify_text(text: str) -> str:
    """PLZ, phone, order numbers, 0,33 — digit-by-digit. No 'Komma', no thousands."""
    if not text:
        return text

    def _vol(m: re.Match[str]) -> str:
        frac = m.group(1)
        spoken = "null " + " ".join(_DIGIT_WORDS[int(d)] for d in frac)
        unit = m.group(0).lower()
        if re.search(r"l", unit):
            return f"{spoken} Liter"
        return spoken

    out = re.sub(r"\b0[.,](\d{1,3})\s*(?:l|liter)?\b", _vol, text, flags=re.I)
    out = re.sub(r"\b1(?:[.,]0)?\s*(?:l|liter)\b", "ein Liter", out, flags=re.I)
    # 4+ digits: PLZ, phone chunks, order numbers — never as thousands
    out = re.sub(r"\b(\d{4,})\b", lambda m: format_digits_for_speech(m.group(1)), out)
    return out


def format_price_for_speech(amount: float) -> str:
    """15.5 -> 'fünfzehn Euro fünfzig'; 12.0 -> 'zwölf Euro'; 0.99 -> 'neunundneunzig Cent'."""
    if amount < 0:
        raise ValueError("negative amounts not supported")
    rounded = round(float(amount) + 1e-9, 2)
    euros = int(rounded)
    cents = int(round((rounded - euros) * 100))
    if cents == 100:
        euros += 1
        cents = 0

    if euros == 0 and cents > 0:
        return _cent_part(cents)
    if cents == 0:
        return _euro_part(euros)
    # Restaurant style: "fünfzehn Euro fünfzig" (= 15,50 €), not "fünfzig Cent"
    return f"{_euro_part(euros)} {_int_to_words(cents)}"


def totals_with_speech(subtotal: float) -> dict:
    speech = format_price_for_speech(subtotal)
    return {
        "subtotal": round(float(subtotal) + 1e-9, 2),
        "total": round(float(subtotal) + 1e-9, 2),
        "totalSpeech": speech,
    }


def speech_hint_for_total(subtotal: float) -> str:
    speech = format_price_for_speech(subtotal)
    return (
        f"Sage den Gesamtpreis EXAKT so: {speech}. "
        "Nicht 'Komma', nicht 'Punkt', keine Ziffern einzeln vorlesen."
    )