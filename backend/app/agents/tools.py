TOOL_DEFINITIONS = [
    {
        "type": "function",
        "name": "get_menu_item",
        "description": (
            "Preis und Details eines Gerichts oder Getränks — IMMER für Preisfragen nutzen. "
            "Bei Bier/Getränken zuerst hier nachschlagen. Wenn nicht gefunden: ehrlich sagen, "
            "keine Marken oder Preise raten."
        ),
        "parameters": {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        },
    },
    {
        "type": "function",
        "name": "get_availability",
        "description": "Prüft ob ein Gericht aktuell verfügbar ist.",
        "parameters": {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        },
    },
    {
        "type": "function",
        "name": "retrieve_rag",
        "description": "Suche in Wissensbasis für Policies, Story, Specials — nicht für Preise.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "type": "function",
        "name": "get_tenant_info",
        "description": "Öffnungszeiten, Adresse, Liefergebiet.",
        "parameters": {
            "type": "object",
            "properties": {"topic": {"type": "string"}},
        },
    },
    {
        "type": "function",
        "name": "get_customer_history",
        "description": "Stammkunde + letzte Bestellung anhand Telefonnummer.",
        "parameters": {
            "type": "object",
            "properties": {"phone": {"type": "string"}},
            "required": ["phone"],
        },
    },
    {
        "type": "function",
        "name": "update_order",
        "description": (
            "Warenkorb und Kundendaten aktualisieren. Standard: items ERSETZEN den Warenkorb. "
            "Nur bei echtem Hinzufuegen: append:true. "
            "Sonderwuensche (ohne Zwiebeln, extra scharf, …) IMMER in items[].note. "
            "Adress-/Namenskorrekturen: customerName/address — ohne items. "
            "Zahlung: paymentMethod bar|karte|online. Telefon: customerPhone."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "qty": {"type": "number"},
                            "note": {
                                "type": "string",
                                "description": "Sonderwunsch/Anmerkung zur Position (z.B. ohne Zwiebeln)",
                            },
                        },
                        "required": ["name", "qty"],
                    },
                },
                "replace": {
                    "type": "boolean",
                    "description": "true = Warenkorb ersetzen (Default wenn items gesendet). false nur mit append.",
                },
                "append": {
                    "type": "boolean",
                    "description": "true = items zum Warenkorb HINZUFUEGEN statt ersetzen",
                },
                "type": {"type": "string", "enum": ["lieferung", "abholung", "delivery", "pickup"]},
                "customerName": {"type": "string"},
                "address": {"type": "string"},
                "customerPhone": {
                    "type": "string",
                    "description": "Telefonnummer des Kunden (Pflicht wenn Session-Telefon fehlt)",
                },
                "paymentMethod": {
                    "type": "string",
                    "enum": ["bar", "karte", "online", "cash", "card"],
                    "description": "Zahlung: bar, karte oder online",
                },
                "addressConfirmed": {
                    "type": "boolean",
                    "description": "true wenn Kunde die Lieferadresse muendlich bestaetigt hat",
                },
                "orderCaptureComplete": {
                    "type": "boolean",
                    "description": "true nachdem Kunde die finale Gesamtbestellung mit Preis bestaetigt hat",
                },
                "note": {"type": "string"},
                "preferredAddressing": {
                    "type": "string",
                    "enum": ["du", "sie"],
                    "description": "Anredeform: 'du' für Duzen mit Vornamen oder 'sie' für Siezen",
                },
                "preferredName": {"type": "string", "description": "Vorname oder Name des Kunden"},
            },
        },
    },
    {
        "type": "function",
        "name": "confirm_order",
        "description": "Bestellung speichern nach klarem Ja.",
        "parameters": {"type": "object", "properties": {}},
    },
]

SLOW_TOOLS = {"retrieve_rag", "get_menu_item", "get_customer_history", "get_availability"}

VOICE_TOOL_DEFINITIONS = TOOL_DEFINITIONS
VOICE_SLOW_TOOLS = SLOW_TOOLS