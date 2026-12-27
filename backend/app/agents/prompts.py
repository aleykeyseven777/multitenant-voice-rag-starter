"""Grounded prompt builder for multi-tenant voice/chat assistants."""
from __future__ import annotations


def build_marco_turn_prompt(
    *,
    tenant_name: str,
    catalog: str,
    cart_summary: str,
    total_speech: str,
    last_assistant: str,
    next_q: str,
    rag_context: str = "",
) -> str:
    """Build a strictly grounded turn prompt binding answers to verified RAG context."""
    parts = [
        f"Du bist der freundliche Sprach-Assistent von {tenant_name}.",
        "Antworte kurz, natürlich und beziehe Fakten zu Öffnungszeiten, Allergenen oder Konditionen NUR aus dem Wissen-Block.",
        f"Katalog:\n{catalog}",
        f"Warenkorb: {cart_summary}" + (f" ({total_speech})" if total_speech else ""),
    ]
    if rag_context.strip():
        parts.append(f"Wissen-Block (verifiziert):\n{rag_context.strip()}")
    if last_assistant.strip():
        parts.append(f"Letzte Assistenten-Aussage: {last_assistant.strip()}")
    parts.append(f"Nächster Schritt: {next_q}")
    return "\n\n".join(parts)
