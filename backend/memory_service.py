
import json
import re

from backend.llm_service import generate_auxiliary_reply
from backend.database.database import save_memory


MEMORY_SYSTEM_INSTRUCTION = """
You are a long-term memory extraction system.

Analyze ONLY the information explicitly stated by the user.

Extract facts that are:
- Clearly stated by the user.
- Useful for future conversations.
- Likely to remain relevant over time.
- Related to the user's preferences, projects, skills, goals,
  work, education, or stable personal details.

DO NOT extract:
- Temporary situations, moods, or daily activities.
- Guesses, assumptions, or information invented by the assistant.
- Passwords, API keys, financial account details, or secrets.
- Sensitive information about health, religion, political beliefs,
  sexual life, or other sensitive personal matters.

Rules:
- Generate specific, descriptive memory keys in snake_case.
- Use separate keys for different projects.
- Do not overwrite unrelated facts with generic keys.
- Keep values short and clear.
- If there is nothing useful to remember, return an empty list.

Return ONLY valid JSON in this exact structure:
{
  "memories": [
    {
      "key": "project_example_name",
      "value": "Description of the project"
    }
  ]
}
"""


def _parse_memory_response(response: str) -> list:
    """Parse and validate the JSON returned by the LLM."""

    response = response.strip()

    # Remove optional Markdown JSON code fences.
    response = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        response,
        flags=re.IGNORECASE
    ).strip()

    data = json.loads(response)

    if not isinstance(data, dict):
        return []

    memories = data.get("memories", [])

    if not isinstance(memories, list):
        return []

    valid_memories = []

    for item in memories[:5]:

        if not isinstance(item, dict):
            continue

        key = str(item.get("key", "")).strip().lower()
        value = str(item.get("value", "")).strip()

        # Validate memory key format.
        if not re.fullmatch(r"[a-z][a-z0-9_]{2,79}", key):
            continue

        # Reject empty or excessively long values.
        if not value or len(value) > 500:
            continue

        valid_memories.append({
            "key": key,
            "value": value
        })

    return valid_memories


def extract_memories(
    user_message: str,
    assistant_response: str = ""
) -> int:
    """
    Extract durable information from a user message
    and save valid memories to SQLite.

    Returns the number of saved memories.
    """

    if not user_message or not user_message.strip():
        return 0

    try:
        prompt = f"""
User message:
{user_message}

Extract only explicitly stated, useful long-term memories.
Remember to return valid JSON only.
"""

        response = generate_auxiliary_reply(
            prompt,
            MEMORY_SYSTEM_INSTRUCTION
        )

        memories = _parse_memory_response(response)

        saved_count = 0

        for memory in memories:
            save_memory(
                memory["key"],
                memory["value"]
            )
            saved_count += 1

        print(
            f"[Memory] Successfully saved {saved_count} memories."
        )

        return saved_count

    except Exception as e:
        print(f"[Memory] Extraction failed: {e}")
        return 0
