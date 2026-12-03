import json
import re

from backend.llm_service import generate_auxiliary_reply
from backend.database.database import get_all_memories


MEMORY_COMMAND_SYSTEM = """
You are a memory command classifier for a Sinhala AI assistant.

Understand Sinhala, Singlish, and mixed Sinhala-English.

Classify the user's message into exactly one intent:

- save: User explicitly asks the assistant to remember or save information.
- retrieve: User asks what the assistant remembers.
- delete: User explicitly asks to forget or delete saved information.
- none: Normal conversation or unrelated request.

Return valid JSON only.

Format:
{
    "intent": "save",
    "search_term": ""
}

Rules:
- Never classify a normal question as delete.
- Asking whether something is remembered is retrieve, not delete.
- Only explicit memory deletion requests are delete.
- If the deletion target is unclear, use an empty search_term.
"""


def detect_memory_command(user_message: str) -> dict:
    """Detect whether the user issued a memory management command."""

    if not user_message or not user_message.strip():
        return {
            "intent": "none",
            "search_term": ""
        }

    try:
        response = generate_auxiliary_reply(
            prompt=user_message,
            system_instruction=MEMORY_COMMAND_SYSTEM
        )

        response = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            response.strip(),
            flags=re.IGNORECASE
        )

        result = json.loads(response)

        intent = result.get("intent", "none")
        search_term = result.get("search_term", "")

        if intent not in {"save", "retrieve", "delete", "none"}:
            intent = "none"

        return {
            "intent": intent,
            "search_term": str(search_term).strip()[:200]
        }

    except Exception as e:
        print(f"[Memory Command] Detection failed: {e}")

        return {
            "intent": "none",
            "search_term": ""
        }