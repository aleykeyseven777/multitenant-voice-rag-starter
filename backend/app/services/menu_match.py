"""Menü-Matching mit Aliases und STT-Normalisierung."""
import re
import unicodedata

STT_ALIASES: dict[str, str] = {
    "fresta": "fanta",
    "fantaa": "fanta",
    "pommes currywurst": "currywurst mit pommes",
    "currywurst pommes": "currywurst mit pommes",
    "cola zero": "coca cola zero",
    "cola 1 liter": "coca cola",
    "coca cola liter": "coca cola",
    "cola liter": "coca cola",
    "flasche cola": "coca cola",
    "eine flasche cola": "coca cola",
    "cola": "coca cola",
    "coke": "coca cola",
    "sprit": "sprite",
    "pizza salami": "pizza salami",
    "pilzbier": "pils 0 5l",
    "pilz bier": "pils 0 5l",
    "pilsbier": "pils 0 5l",
    "koelsch": "pils 0 5l",
    "kölsch": "pils 0 5l",
    "malz bier": "malzbier 0 5l",
    "margarita": "margherita",
    "margerita": "margherita",
    "margherita pizza": "pizza margherita",
    "salami pizza": "pizza salami",
    "tonno": "tonno",
    "tono": "tonno",
    "tunfisch": "thunfisch",
    "thunfisch pizza": "pizza tonno",
    "proschutto": "prosciutto",
    "prosciuto": "prosciutto",
    "prociutto": "prosciutto",
    "fungi": "funghi",
    "diabola": "diavola",
    "quattro formaggi": "pizza quattro formaggi",
    "quattro formagi": "pizza quattro formaggi",
    "formagi": "formaggi",
    "vier kaese": "pizza quattro formaggi",
    "vier kase": "pizza quattro formaggi",
    "vier kase pizza": "pizza quattro formaggi",
    "scharfe pasta": "pasta arrabiata",
    "mozzarella tomaten": "insalata caprese",
    "tomaten mozzarella": "insalata caprese",
    "caprese salat": "insalata caprese",
    "tiramissu": "tiramisu",
    "pannacotta": "panna cotta",
    "panna-cotta": "panna cotta",
    "wasser": "mineralwasser 0 5l",
    "mineralwasser": "mineralwasser 0 5l",
    "gyros teller": "gyrosteller",
    "gyros-teller": "gyrosteller",
    "griechischer teller": "gyrosteller",
    "paulaner": "pils 0 5l",
    "paulaner pils": "pils 0 5l",
}


def normalize_query(name: str) -> str:
    n = (name or "").lower().strip()
    n = n.replace("ß", "ss")
    n = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode()
    n = re.sub(r"[^a-z0-9\s]", " ", n)
    n = re.sub(r"\s+", " ", n).strip()
    for key, val in sorted(STT_ALIASES.items(), key=lambda x: -len(x[0])):
        if key == val:
            continue

        def _repl(m: re.Match[str], key: str = key, val: str = val) -> str:
            if val.endswith(key):
                prefix = val[: -len(key)].rstrip()
                if prefix:
                    before = n[max(0, m.start() - len(prefix) - 1) : m.start()].strip()
                    if before == prefix or before.endswith(prefix):
                        return m.group(0)
            return val

        n = re.sub(rf"\b{re.escape(key)}\b", _repl, n)
    return n


def _score_match(query: str, target: str) -> int:
    if not query or not target:
        return 0
    if query == target:
        return 100
    if query in target:
        return 80 + min(len(query), 20)
    if target in query:
        return 75 + min(len(target), 20)
    q_tokens = set(query.split())
    t_tokens = set(target.split())
    if q_tokens and q_tokens <= t_tokens:
        return 60 + len(q_tokens) * 5
    common = q_tokens & t_tokens
    distinctive_common = common - {"pizza", "pasta", "insalata", "salat", "getränk", "gericht"}
    if distinctive_common:
        return 40 + len(distinctive_common) * 15
    if common:
        return 20
    return 0


_GENERIC_TOKENS = {"pizza", "pasta", "insalata"}
_WEAK_TOKENS = {
    "scharfe", "scharf", "grosse", "grosze", "kleine", "kleiner", "kleines",
    "frische", "hausgemachte", "klassische",
}
_SIZE_TOKEN = re.compile(r"^\d+[a-z]*$")


def _significant_tokens(name_norm: str) -> list[str]:
    tokens: list[str] = []
    for token in name_norm.split():
        if len(token) < 2 or _SIZE_TOKEN.fullmatch(token):
            continue
        tokens.append(token)
    return tokens


def _min_window(tokens: list[str], required: set[str]) -> tuple[int, int] | None:
    """Smallest token span that contains every required token."""
    if not required or not tokens:
        return None
    need = len(required)
    counts = {t: 0 for t in required}
    have = 0
    best: tuple[int, int] | None = None
    left = 0
    for right, tok in enumerate(tokens):
        if tok in counts:
            if counts[tok] == 0:
                have += 1
            counts[tok] += 1
        while have == need and left <= right:
            if best is None or (right - left) < (best[1] - best[0]):
                best = (left, right)
            tok_l = tokens[left]
            if tok_l in counts:
                counts[tok_l] -= 1
                if counts[tok_l] == 0:
                    have -= 1
            left += 1
    return best


def _item_required(item: dict, token_set: set[str]) -> set[str] | None:
    name_toks = _significant_tokens(normalize_query(item.get("name") or ""))
    name_specific = {t for t in name_toks if t not in _GENERIC_TOKENS and t not in _WEAK_TOKENS}
    name_generic = {t for t in name_toks if t in _GENERIC_TOKENS}
    best: set[str] | None = None
    for raw in [item.get("name") or ""] + list(item.get("aliases") or []):
        need_toks = _significant_tokens(normalize_query(raw))
        if not need_toks:
            continue
        specific = [t for t in need_toks if t not in _GENERIC_TOKENS and t not in _WEAK_TOKENS]
        required = set(specific or need_toks)
        # Ingredient-only aliases ("thunfisch") must not book "Pizza Tonno"
        # from "Pizzabrötchen mit Thunfisch" — require the card's category word.
        if name_specific and name_generic and not (required & name_specific):
            # One-token ingredient aliases ("thunfisch") must keep the card's
            # category word. Multi-word aliases ("gemischter salat") are enough.
            if len(required) < 2:
                required = set(required) | name_generic
        if required and all(t in token_set for t in required):
            if best is None or len(required) > len(best):
                best = required
    return best


def find_spoken_items(items: list[dict], user_text: str) -> list[dict]:
    """Match every menu item the customer named in one utterance.

    Uses STT aliases (margarita→margherita, cola→coca cola) and requires the
    specific descriptors so "eine Pizza" does not add every pizza.
    Cola and Cola Zero in the same sentence keep both (separate spans).
    """
    tokens = normalize_query(user_text).split()
    token_set = set(tokens)
    cands: list[tuple[int, int, int, int, set[str], dict]] = []
    for item in items:
        name = item.get("name") or ""
        req = _item_required(item, token_set)
        if not req or not name:
            continue
        win = _min_window(tokens, req)
        if win is None:
            continue
        a, b = win
        cands.append((len(req), -(b - a), a, b, req, item))

    cands.sort(key=lambda t: (t[0], t[1], t[2], t[3]), reverse=True)
    used = [False] * len(tokens)
    picked: list[tuple[int, dict]] = []
    seen: set[str] = set()
    for _nreq, _span, a, b, req, item in cands:
        name = item.get("name") or ""
        if name in seen:
            continue
        leftover = set(req)
        claim: list[int] = []
        for i in range(a, b + 1):
            if not used[i] and tokens[i] in leftover:
                claim.append(i)
                leftover.remove(tokens[i])
        if leftover:
            continue
        for i in claim:
            used[i] = True
        seen.add(name)
        picked.append((a, item))
    picked.sort(key=lambda x: x[0])
    return [item for _, item in picked]


_REPLACE_HINT = re.compile(
    r"\b(statt|anstatt|sondern|austausch|tauschen)\b",
    re.I,
)


def extract_replace_pair(
    user_text: str,
    menu: list[dict],
    cart: list | None,
) -> tuple[dict, dict] | None:
    """Clear 'statt X Y' against cart+table. None if not a 1:1 swap."""
    if not _REPLACE_HINT.search(user_text or ""):
        return None
    cart_names = {
        normalize_query(c.get("name") or "")
        for c in (cart or [])
        if isinstance(c, dict) and (c.get("name") or "").strip()
    }
    if not cart_names:
        return None
    spoken = find_spoken_items(menu, user_text)
    in_cart: list[dict] = []
    not_cart: list[dict] = []
    seen: set[str] = set()
    for item in spoken:
        name = (item.get("name") or "").strip()
        q = normalize_query(name)
        if not q or q in seen:
            continue
        seen.add(q)
        if q in cart_names:
            in_cart.append(item)
        else:
            not_cart.append(item)
    if len(in_cart) == 1 and len(not_cart) == 1:
        return in_cart[0], not_cart[0]
    return None


def is_repeat_user_turn(dialogue: list[dict] | None, user_text: str) -> bool:
    """True when STT sent the same customer line again (echo / duplicate hypothesis)."""
    text = (user_text or "").strip()
    if len(text) < 4:
        return False
    last = ""
    for turn in reversed(dialogue or []):
        if turn.get("role") == "user":
            last = str(turn.get("text") or "").strip()
            break
    if not last:
        return False
    return normalize_query(last) == normalize_query(text)


_UNMATCHED_STOP = {
    "ja", "jo", "nein", "nee", "bitte", "gerne", "gern", "ich", "wir", "haette", "hatte",
    "haetten", "moechte", "moechten", "wurde", "wuerde", "wollte", "will",
    "eine", "ein", "einen", "eins", "zwei", "drei", "zwo",
    "vier", "grosse", "grosze", "kleinen", "kleine", "und", "sowie", "plus", "auch",
    "noch", "mal", "heute", "der", "die", "das", "habt", "ihr", "haben", "nicht",
    "auf", "karte", "bestellen", "schon", "erstmal", "danke", "schoen",
    "stimmt", "genau", "richtig", "okay", "ok", "klar", "passt", "also", "warte",
    "moment", "hmm", "aha", "selbst", "holen", "abholen", "liefern", "lieferung",
    "abholung", "bar", "paypal", "online", "adresse", "hausnummer", "strasse",
    "bring", "bringen", "sonst", "etwas", "was", "dann", "hier", "dort",
    "mehr", "fertig", "alles", "war", "es",
    "von", "den", "dem", "des", "vom", "stueck", "stuck", "irgendwie",
    "haette", "hatte", "gerne", "gern",
    "vielleicht", "eventuell", "wahrscheinlich", "vermutlich", "eigentlich",
    "irgendwelche", "irgendwas", "irgendwie", "irgendeine", "irgendein",
    "ware", "waere", "waer", "haette", "einfach", "halt", "doch", "nur",
    "statt", "anstatt", "sondern", "dazu", "form",
    "welche", "welcher", "welches", "habt", "hast", "gibt", "gibts",
    "oder", "aber", "weil", "wenn", "naja", "quasi", "bisschen",
    "dankeschoen", "schoen", "waere", "gerichte", "gericht",
    "habt", "koennt", "koennen", "kannst", "wuerdest",
}

QTY_WORDS = {
    "ein": 1, "eine": 1, "einen": 1, "eins": 1, "einem": 1, "einer": 1,
    "zwei": 2, "zwo": 2, "drei": 3, "vier": 4, "fuenf": 5,
    "sechs": 6, "sieben": 7, "acht": 8, "neun": 9, "zehn": 10,
}
_QTY_SKIP = {
    "grosse", "grosze", "kleinen", "kleine", "kleiner", "kleines",
    "die", "der", "das", "den", "dem", "des", "von", "vom",
    "noch", "mal", "bitte", "stueck", "stuck",
}


def quantities_for_matched(user_text: str, matched: list[dict]) -> list[int]:
    """Spoken Anzahl vor jedem Treffer (zwei große Pizza … → 2)."""
    tokens = normalize_query(user_text).split()
    qtys: list[int] = []
    for item in matched:
        qty = 1
        needles = []
        for raw in [item.get("name") or ""] + list(item.get("aliases") or []):
            n = normalize_query(raw)
            if n:
                needles.append(n.split())
        needles.sort(key=len, reverse=True)
        found_at: int | None = None
        for needle in needles:
            if not needle:
                continue
            span = len(needle)
            for i in range(0, len(tokens) - span + 1):
                if tokens[i : i + span] == needle:
                    found_at = i
                    break
            if found_at is not None:
                break
        if found_at:
            j = found_at - 1
            while j >= 0 and tokens[j] in _QTY_SKIP:
                j -= 1
            if j >= 0:
                prev = tokens[j]
                if prev in QTY_WORDS:
                    qty = QTY_WORDS[prev]
                elif prev.isdigit():
                    qty = max(1, min(int(prev), 20))
                elif prev.endswith("mal") and prev[:-3] in QTY_WORDS:
                    qty = QTY_WORDS[prev[:-3]]
        qtys.append(qty)
    return qtys


def is_food_like_unknown(phrase: str, menu: list[dict]) -> bool:
    """True if leftover looks like a dish name on this card — not any token > 2 chars."""
    from difflib import SequenceMatcher

    q = normalize_query(phrase)
    if len(q) < 4:
        return False
    q_toks = {
        t
        for t in q.split()
        if len(t) >= 4 and t not in _GENERIC_TOKENS and t not in _WEAK_TOKENS
    }
    for item in menu or []:
        cands = [item.get("name") or ""] + list(item.get("aliases") or [])
        for raw in cands:
            n = normalize_query(raw)
            if len(n) < 4:
                continue
            if n in _CATEGORY_ALIAS_TOKENS:
                continue
            if q == n or (len(q) >= 6 and (q in n or n in q)):
                return True
            n_toks = {t for t in n.split() if len(t) >= 4 and t not in _GENERIC_TOKENS} - _CATEGORY_ALIAS_TOKENS
            if q_toks and n_toks and (q_toks & n_toks):
                return True
            for qt in q.split():
                for nt in n.split():
                    if nt in _CATEGORY_ALIAS_TOKENS or qt in _CATEGORY_ALIAS_TOKENS:
                        continue
                    if len(nt) >= 5 and len(qt) >= 8 and (qt.startswith(nt) or nt.startswith(qt)):
                        return True
            if SequenceMatcher(None, q, n).ratio() >= 0.78:
                return True
    return False


def unmatched_food_phrase(user_text: str, matched: list[dict]) -> str:
    """Leftover food words after known menu items are removed (e.g. Pizzabrötchen)."""
    remaining = normalize_query(user_text)
    names: list[str] = []
    for item in matched or []:
        names.append(normalize_query(item.get("name") or ""))
        names.extend(normalize_query(a) for a in (item.get("aliases") or []))
        names.extend(_significant_tokens(normalize_query(item.get("name") or "")))
        for a in item.get("aliases") or []:
            names.extend(_significant_tokens(normalize_query(a)))
    for n in sorted({x for x in names if x}, key=len, reverse=True):
        remaining = re.sub(rf"\b{re.escape(n)}\b", " ", remaining)
    tokens = [
        t for t in remaining.split()
        if t not in _UNMATCHED_STOP and len(t) > 2 and not t.isdigit()
    ]
    if not tokens:
        return ""
    return " ".join(tokens)


_CATEGORY_KEYS = {
    "nudel": "Pasta",
    "nudeln": "Pasta",
    "nudelgericht": "Pasta",
    "nudelgerichte": "Pasta",
    "pasta": "Pasta",
    "spaghetti": "Pasta",
    "penne": "Pasta",
    "salat": "Salate",
    "salate": "Salate",
    "dessert": "Dessert",
    "nachtisch": "Dessert",
    "getraenk": "Getränke",
    "getrank": "Getränke",
    "getranke": "Getränke",
}


_CATEGORY_ALIAS_TOKENS = {
    "dessert", "desserts", "nachtisch", "getrank", "getranke", "getraenk", "getraenke",
}

# Interrogative / request-to-explain — not a topic list (no desserts, hours, allergens, …).
_QUESTION_RE = re.compile(
    r"\?|"
    r"\b("
    r"was|wie|wo|wann|welche|welcher|welches|wer|warum|wieso|weshalb|"
    r"habt ihr|haben sie|gibt es|gibts|"
    r"kannst du|koennt ihr|koennen sie|"
    r"sagen|wissen|erklaer|erzaehl"
    r")\b",
    re.I,
)


def is_knowledge_question(text: str) -> bool:
    """True when the utterance is a question, not a dish order. Topic-agnostic."""
    t = normalize_query(text or "")
    if len(t) < 4:
        return False
    return bool(_QUESTION_RE.search(t))


_INQUIRY_RE = re.compile(
    r"(?:\?$)|"
    r"\b(habt ihr|haben sie|gibt es|gibts|wie gro(?:ss|ß)|wie viel|"
    r"was kostet|was macht|welche gro|"
    r"irgendwas in form|nudelgericht)\b|"
    r"^(was|wie|wo|wann|welche|welcher|welches)\b",
    re.I,
)


def is_menu_inquiry(text: str) -> bool:
    """Question about the card (size, price, 'habt ihr …') — do not book items."""
    t = normalize_query(text or "")
    if len(t) < 3:
        return False
    raw = (text or "").strip()
    if raw.endswith("?"):
        return True
    return bool(_INQUIRY_RE.search(t) or _INQUIRY_RE.search(raw))


def category_offer_reply(user_text: str, menu: list[dict]) -> str:
    """If the customer asked for a category (Nudeln, Salat…), list matching dishes."""
    tokens = normalize_query(user_text).split()
    cat = None
    for tok in tokens:
        for key, label in _CATEGORY_KEYS.items():
            if tok == key or tok.startswith(key):
                cat = label
                break
        if cat:
            break
    if not cat:
        return ""
    names = []
    for it in menu or []:
        if (it.get("category") or "") != cat:
            continue
        name = (it.get("name") or "").strip()
        if name:
            names.append(name)
    if not names:
        return ""
    if len(names) == 1:
        listed = names[0]
    elif len(names) == 2:
        listed = f"{names[0]} und {names[1]}"
    else:
        listed = ", ".join(names[:-1]) + " und " + names[-1]
    return f"Ja, {listed}. Was möchtest du davon?"


_VOL_LITER = re.compile(r"\b(?:ein(?:en|e)?|1)\s*(?:liter|l)\b|\b1l\b|\beinliter\b", re.I)
_VOL_HALF = re.compile(r"\bhalbe[rn]?\s+liter\b|\b0[.,\s]*5\s*l(?:iter)?\b", re.I)
_VOL_033 = re.compile(r"\b0[.,\s]*33\s*l?(?:iter)?\b|\bnull\s+drei\s+drei\b", re.I)
_ITEM_VOL = re.compile(r"0[.,](\d{1,3})\s*l", re.I)
_ITEM_LITER = re.compile(r"(?:^|\s)1(?:[.,]0)?\s*l(?:iter)?\b", re.I)


def parse_item_volume_ml(item: dict | str) -> int | None:
    """Volume printed on the menu line, e.g. 'Cola 0.33l' → 330."""
    raw = item if isinstance(item, str) else " ".join(
        [str(item.get("name") or "")] + [str(a) for a in (item.get("aliases") or [])]
    )
    t = raw.lower().replace(" ", "")
    if _ITEM_LITER.search(raw):
        return 1000
    m = _ITEM_VOL.search(raw)
    if not m:
        return None
    frac = m.group(1)
    if len(frac) == 1:
        return int(frac) * 100
    if len(frac) == 2:
        return int(frac) * 10
    return int(frac[:3])


def parse_requested_volume_ml(user_text: str) -> int | None:
    """Volume the customer asked for, from original speech (before aliases)."""
    t = (user_text or "").lower()
    found: list[int] = []
    if _VOL_HALF.search(t):
        found.append(500)
    if _VOL_033.search(t):
        found.append(330)
    if _VOL_LITER.search(t) or re.search(r"\bliter\b", t):
        found.append(1000)
    uniq = list(dict.fromkeys(found))
    if len(uniq) == 1:
        return uniq[0]
    return None


_DRINK_SIZE_TOKS = {
    "cola", "coca", "coke", "fanta", "sprite", "wasser", "mineralwasser",
    "pils", "bier", "getraenk", "spezi", "limonade", "saft", "schorle",
}
_GROSS_BEFORE = re.compile(r"\bgrosse[nrs]?\s+(\w+)\b")


def _fold_de(text: str) -> str:
    n = (text or "").lower().replace("ß", "ss")
    n = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode()
    n = re.sub(r"[^a-z0-9\s]", " ", n)
    return re.sub(r"\s+", " ", n).strip()


def drink_keys_for_item(item: dict) -> list[str]:
    keys: list[str] = []
    for raw in [item.get("name") or ""] + list(item.get("aliases") or []):
        for tok in _fold_de(raw).split():
            if tok[0:1].isdigit():
                continue
            if tok in _DRINK_SIZE_TOKS or any(d in tok for d in ("cola", "fanta", "sprite")):
                if tok not in keys:
                    keys.append(tok)
    return keys


def item_asked_large(user_text: str, item: dict) -> bool:
    """True when 'große Cola' modifies this drink — not 'große Pizza'."""
    keys = set(drink_keys_for_item(item))
    if not keys:
        return False
    t = _fold_de(user_text)
    for m in _GROSS_BEFORE.finditer(t):
        if m.group(1) in keys:
            return True
    return False


def split_size_mismatch(
    user_text: str, matched: list[dict]
) -> tuple[list[dict], list[dict], int | None]:
    """Items whose printed size differs from the spoken size (Liter / große vs 0,33)."""
    req = parse_requested_volume_ml(user_text)
    ok: list[dict] = []
    pending: list[dict] = []
    inferred_large = False
    for item in matched or []:
        have = parse_item_volume_ml(item)
        if have is None:
            ok.append(item)
            continue
        if req is not None and have != req:
            pending.append(item)
        elif req is None and have < 500 and item_asked_large(user_text, item):
            pending.append(item)
            inferred_large = True
        else:
            ok.append(item)
    if not pending:
        return list(matched or []), [], req
    return ok, pending, req if req is not None else (1000 if inferred_large else req)


def is_size_offer_pending(last_assistant: str) -> bool:
    last = (last_assistant or "").lower()
    return "ist das auch okay" in last or (
        "haben wir nur als" in last and "okay" in last
    )


def build_size_offer(item: dict, available_ml: int, user_text: str = "") -> str:
    """Ask before booking when the customer wanted a size we don't sell."""
    from app.services.price_speech import format_volume_for_speech

    name = re.sub(r"\s*0[.,]\d+\s*l\s*$", "", (item.get("name") or "").strip(), flags=re.I)
    name = re.sub(r"\s*1(?:[.,]0)?\s*l\s*$", "", name, flags=re.I).strip() or (item.get("name") or "das Getränk")
    have = format_volume_for_speech(available_ml)
    if item_asked_large(user_text, item):
        spoken = "Cola" if "cola" in name.lower() else name
        return f"Du meintest große {spoken}. Wir haben nur {have}. Ist das auch okay?"
    return f"{name} haben wir nur als {have}. Ist das auch okay?"


def resolve_menu_item(menu: list[dict], name: str = "", item_id: str = "") -> dict | None:
    """Resolve a spoken/JSON name to a real menu row. None if not on the card."""
    nid = (item_id or "").strip()
    if nid:
        for it in menu or []:
            if str(it.get("id") or "") == nid or str(it.get("slug") or "") == nid:
                return it
    raw = (name or "").strip()
    if not raw:
        return None
    q = normalize_query(raw)
    for it in menu or []:
        if normalize_query(it.get("name") or "") == q:
            return it
    spoken = find_spoken_items(menu or [], raw)
    if len(spoken) == 1:
        return spoken[0]
    return find_menu_item(menu or [], "", raw, min_score=80)


def find_menu_item(items: list[dict], tenant_id: str, name: str, min_score: int = 50) -> dict | None:
    query = normalize_query(name)
    if not query:
        return None
    best_item: dict | None = None
    best_score = 0
    for item in items:
        item_tid = item.get("tenant_id")
        if item_tid and tenant_id and item_tid != tenant_id:
            continue
        names = [normalize_query(item.get("name", ""))]
        names.extend(normalize_query(a) for a in (item.get("aliases") or []))
        for candidate in names:
            score = _score_match(query, candidate)
            if score > best_score:
                best_score = score
                best_item = item
    return best_item if best_score >= min_score else None


def order_number_from_id(order_id: str) -> str:
    compact = re.sub(r"\D", "", order_id)
    return compact[-4:] if len(compact) >= 4 else compact or "0000"


def merge_cart_lines(
    cart: list[dict],
    new_lines: list[dict],
    replace: bool | None = None,
    *,
    append: bool = False,
) -> list[dict]:
    # Default: replace cart (voice agents re-send full order often; merge caused qty inflation).
    if replace is None and not append and cart:
        existing = {str(c.get("name") or "") for c in cart}
        incoming = {str(l.get("name") or "") for l in new_lines}
        if existing and not existing <= incoming:
            append = True
    if replace is None:
        replace = not append
    if replace:
        return [dict(line) for line in new_lines]
    merged = [dict(line) for line in cart]
    for line in new_lines:
        found = False
        for existing in merged:
            if existing["name"] == line["name"] and existing.get("note", "") == line.get("note", ""):
                existing["qty"] = int(existing.get("qty", 1)) + int(line.get("qty", 1))
                found = True
                break
        if not found:
            merged.append(dict(line))
    return merged