import random

from app.agents.prompts import FILLER_PRESETS

THINKING_FILLERS: list[str] = [
    "Einen Moment …",
    "Alles klar …",
    "Moment …",
    "Verstanden …",
]

TOOL_FILLERS: dict[str, list[str]] = {
    "get_menu_item": [
        "Moment, ich schau kurz in der Karte nach.",
        "Einen Augenblick, ich guck das in der Speisekarte nach.",
        "Kurz in der Karte nachschauen …",
    ],
    "get_availability": [
        "Moment, ich prüfe kurz die Verfügbarkeit.",
        "Ich schau eben nach, ob das da ist.",
    ],
    "retrieve_rag": [
        "Moment, ich schau das kurz nach.",
        "Einen Augenblick, ich finde die Info.",
    ],
    "get_customer_history": [
        "Moment, ich ruf Ihre Daten kurz auf.",
        "Einen Augenblick, ich schau in Ihrem Kundenprofil nach.",
    ],
    "confirm_order": [
        "Einen Moment, ich bestätige die Bestellung.",
        "Alles klar, ich geb das kurz durch.",
    ],
}


def pick_filler(tenant_config: dict, tool_name: str | None = None) -> str:
    if tool_name and tool_name in TOOL_FILLERS:
        return random.choice(TOOL_FILLERS[tool_name])
    phrases = tenant_config.get("filler_phrases")
    if not phrases:
        preset = tenant_config.get("preset", "friendly_waiter")
        phrases = FILLER_PRESETS.get(preset, FILLER_PRESETS["friendly_waiter"])
    return random.choice(phrases)


def pick_thinking_filler(tenant_config: dict | None = None) -> str:
    cfg = tenant_config or {}
    phrases = cfg.get("thinking_fillers") or THINKING_FILLERS
    return random.choice(phrases)