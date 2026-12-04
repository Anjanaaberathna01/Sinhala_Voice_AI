import json
import re

from backend.llm_service import generate_auxiliary_reply

from backend.database.database import (
    create_task,
    get_tasks,
    get_task,
    update_task,
    delete_task,
    save_pending_task_deletion,
    get_pending_task_deletion,
    clear_pending_task_deletion
)


TASK_COMMAND_SYSTEM = """
You are a task command classifier for a Sinhala AI assistant.

Understand Sinhala, Singlish, and mixed Sinhala-English.

Classify the user's message into exactly one intent:

- create: Create a new task.
- retrieve: Retrieve or list existing tasks.
- update: Update an existing task's details.
- complete: Mark a task as completed.
- delete: Request deletion of a task.
- confirm: Confirm a previously requested task deletion.
- cancel: Cancel a pending task deletion.
- none: Normal conversation or unrelated request.

Return valid JSON only.

Format:
{
    "intent": "create",
    "task_title": "",
    "search_term": "",
    "priority": "medium",
    "due_date": "",
    "status": ""
}

Rules:
- Do not classify normal conversation as a task command.
- Only classify clear task-related requests.
- If a pending deletion exists, affirmative responses
  should be classified as confirm.
- If a pending deletion exists, rejection responses
  should be classified as cancel.
- Confirmation responses take priority over delete keywords.
- Never delete a task without explicit confirmation.
- Default priority is medium.
- Valid priorities: low, medium, high, urgent.
- Valid statuses: pending, in_progress, completed.
- If information is missing, return an empty string.
"""


def detect_task_command(
    user_message: str,
    has_pending_deletion: bool = False
) -> dict:
    """Detect task management commands."""

    if not user_message or not user_message.strip():
        return {
            "intent": "none",
            "task_title": "",
            "search_term": "",
            "priority": "medium",
            "due_date": "",
            "status": ""
        }

    try:
        if not has_pending_deletion:
            has_pending_deletion = bool(
                get_pending_task_deletion()
            )

        classification_prompt = f"""
Pending task deletion exists:
{has_pending_deletion}

User message:
{user_message}
"""

        response = generate_auxiliary_reply(
            prompt=classification_prompt,
            system_instruction=TASK_COMMAND_SYSTEM
        )

        response = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            response.strip(),
            flags=re.IGNORECASE
        )

        result = json.loads(response)

        intent = result.get("intent", "none")

        allowed_intents = {
            "create", "retrieve", "update",
            "complete", "delete", "confirm",
            "cancel", "none"
        }

        if intent not in allowed_intents:
            intent = "none"

        priority = result.get("priority", "medium")

        if priority not in {
            "low", "medium", "high", "urgent"
        }:
            priority = "medium"

        status = result.get("status", "")

        if status not in {
            "", "pending", "in_progress", "completed"
        }:
            status = ""

        return {
            "intent": intent,
            "task_title": str(
                result.get("task_title", "")
            ).strip()[:200],
            "search_term": str(
                result.get("search_term", "")
            ).strip()[:200],
            "priority": priority,
            "due_date": str(
                result.get("due_date", "")
            ).strip()[:50],
            "status": status
        }

    except Exception as e:
        print(f"[Task Command] Detection failed: {e}")

        return {
            "intent": "none",
            "task_title": "",
            "search_term": "",
            "priority": "medium",
            "due_date": "",
            "status": ""
        }