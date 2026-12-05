import json
import re

from backend.llm_service import generate_auxiliary_reply
from backend.database.database import (
    get_all_memories,
    get_pending_memory_deletion,
    save_pending_memory_deletion,
    clear_pending_memory_deletion,
    delete_memory
)

MEMORY_COMMAND_SYSTEM = """
You are a memory command classifier for a Sinhala AI assistant.

Understand Sinhala, Singlish, and mixed Sinhala-English.

Classify the user's message into exactly one intent:

- save: User explicitly asks the assistant to remember or save information.
- retrieve: User asks what the assistant remembers.
- delete: User explicitly asks to forget or delete saved information.
- confirm: User explicitly confirms a previously requested memory deletion.
- cancel: User rejects or cancels a previously requested memory deletion.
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
- If a pending deletion confirmation exists and the user gives
  an affirmative response such as "ඔව්", "හරි", "yes",
  "confirm", or "delete කරන්න", classify as confirm.
- If a pending deletion confirmation exists and the user
  rejects it, classify as cancel.
- If the user explicitly requests deletion of a new named
  target, classify as delete.
- Confirmation responses must take priority over delete
  keywords when the user is answering a pending request.

IMPORTANT MEMORY CLASSIFICATION RULES:

- Only classify as "save" when the user explicitly asks
  the assistant to remember or store personal information
  for future conversations.

- Never classify task creation requests as "save".

- Never classify task updates, task completion,
  task retrieval, or task deletion requests as "save".

- Requests containing task, add task, create task,
  reminder, schedule, or similar task-management
  instructions must return intent "none",
  unless the user explicitly asks to remember a
  personal fact separately.

- Do not assume that every new piece of information
  should be saved as a memory.

- If the user is asking the assistant to perform an action,
  rather than remember personal information,
  return intent "none".
  
"""


def detect_memory_command(
    user_message: str,
    has_pending_deletion: bool = False
) -> dict:
    """Detect whether the user issued a memory management command."""

    if not user_message or not user_message.strip():
        return {
            "intent": "none",
            "search_term": ""
        }

    try:
        if not has_pending_deletion:
            has_pending_deletion = bool(get_pending_memory_deletion())
                
        classification_prompt = f"""
Pending deletion confirmation exists:
{has_pending_deletion}

User message:
{user_message}
"""

        response = generate_auxiliary_reply(
            prompt=classification_prompt,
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

        if intent not in {
            "save", "retrieve", "delete",
            "confirm", "cancel", "none"
        }:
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

    
def find_matching_memories(search_term: str) -> list:
    """Find saved memories matching the user's search term."""

    if not search_term or not search_term.strip():
        return []

    memories = get_all_memories()

    search_words = set(
        re.findall(r"[a-z0-9]+", search_term.lower())
    )

    search_words.update(
        re.findall(r"[\u0D80-\u0DFF]+", search_term)
    )

    matches = []

    for memory in memories:
        key = memory["memory_key"].lower()
        value = memory["memory_value"].lower()

        combined_text = f"{key.replace('_', ' ')} {value}"

        if search_term.lower() in combined_text:
            matches.append(dict(memory))
            continue

        matched_words = sum(
            1 for word in search_words
            if word in combined_text
        )

        if search_words and matched_words / len(search_words) >= 0.5:
            matches.append(dict(memory))

    return matches

def request_memory_deletion(search_term: str) -> dict:
    """Prepare matching memories for deletion confirmation."""

    if not search_term or not search_term.strip():
        return {
            "status": "clarification_required",
            "memories": [],
            "message": "ඔයාට delete කරන්න ඕනේ මොන memory එකද? කරුණාකර ඒකේ විස්තරය කියන්න."
        }

    matches = find_matching_memories(search_term)

    if not matches:
        return {
            "status": "not_found",
            "message": "ඒකට අදාළව මතකයේ කිසිවක් හමු වුණේ නැහැ."
        }

    memory_ids = [memory["id"] for memory in matches]

    save_pending_memory_deletion(memory_ids)

    memory_details = [
        {
            "id": memory["id"],
            "key": memory["memory_key"],
            "value": memory["memory_value"]
        }
        for memory in matches
    ]

    return {
        "status": "confirmation_required",
        "memories": memory_details,
        "message": (
            f"මට අදාළ memories {len(matches)} ක් හමු වුණා. "
            "මේවා delete කරන්නද? කරුණාකර තහවුරු කරන්න."
        )
    }

def confirm_memory_deletion(confirmed: bool) -> dict:
    """Delete pending memories only after explicit confirmation."""

    pending_ids = get_pending_memory_deletion()

    if not pending_ids:
        return {
            "status": "no_pending_request",
            "message": "තහවුරු කිරීමට pending memory deletion request එකක් නැහැ."
        }

    if not confirmed:
        clear_pending_memory_deletion()

        return {
            "status": "cancelled",
            "message": "හරි, කිසිම memory එකක් delete කළේ නැහැ."
        }

    existing_memories = {
        memory["id"]: memory
        for memory in get_all_memories()
    }

    deleted_ids = []

    for memory_id in pending_ids:
        if memory_id in existing_memories:
            delete_memory(memory_id)
            deleted_ids.append(memory_id)

    clear_pending_memory_deletion()

    return {
        "status": "deleted",
        "deleted_ids": deleted_ids,
        "message": f"මතකයන් {len(deleted_ids)} ක් සාර්ථකව delete කළා."
    }