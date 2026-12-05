import json
import re

from backend.llm_service import generate_auxiliary_reply
from datetime import date, timedelta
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
- For update commands:
  - search_term must contain the existing task title.
  - task_title must contain the new title only if the user
    explicitly requests a title change.
  - priority must be empty if the user does not request
    a priority change.
  - due_date must be empty if the user does not request
    a due date change.
- For complete commands, search_term must contain
  the existing task title.
- For create commands, default priority is medium.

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

For retrieve commands, identify the requested task status:

- Pending tasks:
  Sinhala: "pending tasks", "තවම ඉවර නැති tasks"
  Singlish: "pending tasks tika", "iwara nokarapu tasks"
  Set status to "pending".

- In-progress tasks:
  Sinhala: "දැනට කරගෙන යන tasks", "කරමින් ඉන්න tasks"
  Singlish: "karagena yana tasks", "karamin inna tasks"
  Set status to "in_progress".

- Completed tasks:
  Sinhala: "සම්පූර්ණ කරපු tasks", "ඉවර කරපු tasks"
  Singlish: "complete karapu tasks", "iwara karapu tasks"
  Set status to "completed".

- If the user asks for all tasks without specifying a status,
  return an empty status.

- Do not assume a status when the user does not specify one.

- If information is missing, return an empty string.

"""

def normalize_due_date(value: str) -> str:
    """Convert relative date expressions into YYYY-MM-DD."""

    if not value:
        return ""

    value = value.strip().lower()

    today = date.today()

    # Today
    if value in {"අද", "ada", "today"}:
        return today.isoformat()

    # Tomorrow
    if value in {"හෙට", "heta", "tomorrow"}:
        return (today + timedelta(days=1)).isoformat()

    # Day after tomorrow
    if value in {"අනිද්දා", "anidda", "day after tomorrow"}:
        return (today + timedelta(days=2)).isoformat()

    # Already formatted date
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        return ""
    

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

        priority = result.get("priority", "")

        if priority not in {
            "", "low", "medium", "high", "urgent"
        }:
            priority = ""

        if intent == "create" and not priority:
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
            "due_date": normalize_due_date(
            str(result.get("due_date", "")).strip()
            ),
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

def create_task_command(
    title: str,
    priority: str = "medium",
    due_date: str = None,
    description: str = None
) -> dict:
    """Create a new task."""

    if not title or not title.strip():
        return {
            "status": "error",
            "message": "Task එකේ නම ලබා දෙන්න."
        }

    if priority not in {"low", "medium", "high", "urgent"}:
        priority = "medium"

    try:
        task_id = create_task(
            title=title.strip(),
            description=description,
            priority=priority,
            due_date=due_date
        )

        return {
            "status": "created",
            "task_id": task_id,
            "message": f"Task එක සාර්ථකව create කළා: {title}"
        }

    except Exception as e:
        print(f"[Task Create] Failed: {e}")

        return {
            "status": "error",
            "message": "Task එක create කිරීමේදී ගැටලුවක් ඇති වුණා."
        }


def retrieve_tasks_command(
    status: str = "all"
) -> dict:
    """Retrieve tasks with optional status filtering."""

    if status not in {
        "all", "pending", "in_progress", "completed"
    }:
        status = "all"

    try:
        tasks = get_tasks(status=status)

        return {
            "status": "success",
            "total": len(tasks),
            "tasks": tasks,
            "message": (
                f"Tasks {len(tasks)} ක් හමු වුණා."
                if tasks
                else "දැනට කිසිම Task එකක් නැහැ."
            )
        }

    except Exception as e:
        print(f"[Task Retrieve] Failed: {e}")

        return {
            "status": "error",
            "message": "Tasks ලබාගැනීමේදී ගැටලුවක් ඇති වුණා."
        }


def generate_task_summary(
    user_message: str,
    tasks: list
) -> str:
    """Generate a natural task summary in the user's language."""

    system_instruction = """
You are a friendly personal assistant.

Your job is to summarize the user's task list.

Language rules:

Language detection is extremely important.

First, identify the language of the user's original message.

- Sinhala script input → Reply ONLY in Sinhala.
- English input → Reply ONLY in English.
- Singlish (Romanized Sinhala) → Reply in natural Sinhala.
- Mixed Sinhala-English input → Reply naturally using the same language style.

Examples:
User: "What are my tasks?"
Assistant: "You have one task: Learn Python. It is pending, has high priority, and is due on December 10, 2026."

User: "මගේ tasks මොනවාද?"
Assistant: "ඔයාට එක Task එකක් තියෙනවා. ඒ Learn Python. ඒක pending තත්ත්වයේ තියෙනවා."

Never reply in Sinhala when the user's message is entirely in English.
Never reply in English when the user's message is entirely in Sinhala.


Important rules:
- Mention the total number of tasks.
- Briefly mention each task's title, status, priority and due date
  when available.
- Keep task titles exactly as provided.
- Never invent task details or dates.
- Use short, natural, speech-friendly sentences.
- Do not use markdown, bullet points or emojis.
- If there are no tasks, clearly say that there are no tasks.
"""

    try:
        prompt = f"""
User's original message:
{user_message}

Task data:
{json.dumps(tasks, ensure_ascii=False, indent=2)}

Generate a natural response for the user.
"""

        response = generate_auxiliary_reply(
            prompt=prompt,
            system_instruction=system_instruction
        )

        return response.strip()

    except Exception as e:
        print(f"[Task Summary] Failed: {e}")

        return (
            f"Tasks {len(tasks)} ක් හමු වුණා."
            if tasks
            else "දැනට කිසිම Task එකක් නැහැ."
        )
    

def find_matching_tasks(search_term: str) -> list:
    """Find tasks matching a title or description."""

    if not search_term or not search_term.strip():
        return []

    tasks = get_tasks(status="all")

    search_term = search_term.lower().strip()

    matches = []

    for task in tasks:
        title = task["title"].lower()
        description = (task["description"] or "").lower()

        combined_text = f"{title} {description}"

        if search_term in combined_text:
            matches.append(task)

    return matches


def update_task_by_name(
    search_term: str,
    title: str = None,
    priority: str = None,
    due_date: str = None
) -> dict:
    """Update a task using its name."""

    matches = find_matching_tasks(search_term)

    if not matches:
        return {
            "status": "not_found",
            "message": "ඒ Task එක හමු වුණේ නැහැ."
        }

    if len(matches) > 1:
        return {
            "status": "multiple_matches",
            "tasks": matches,
            "message": "Tasks කිහිපයක් හමු වුණා. නිවැරදි Task එක තෝරන්න."
        }

    task_id = matches[0]["id"]

    return update_task_command(
        task_id=task_id,
        title=title,
        priority=priority,
        due_date=due_date
    )


def complete_task_by_name(search_term: str) -> dict:
    """Complete a task using its name."""

    matches = find_matching_tasks(search_term)

    if not matches:
        return {
            "status": "not_found",
            "message": "ඒ Task එක හමු වුණේ නැහැ."
        }

    if len(matches) > 1:
        return {
            "status": "multiple_matches",
            "tasks": matches,
            "message": "Tasks කිහිපයක් හමු වුණා. නිවැරදි Task එක තෝරන්න."
        }

    task_id = matches[0]["id"]

    return complete_task_command(task_id)


def update_task_command(
    task_id: int,
    title: str = None,
    description: str = None,
    priority: str = None,
    due_date: str = None
) -> dict:
    """Update an existing task."""

    task = get_task(task_id)

    if not task:
        return {
            "status": "not_found",
            "message": "ඒ Task එක හමු වුණේ නැහැ."
        }

    if priority and priority not in {
        "low", "medium", "high", "urgent"
    }:
        return {
            "status": "error",
            "message": "Priority එක නිවැරදි නැහැ."
        }

    try:
        updated = update_task(
            task_id=task_id,
            title=title,
            description=description,
            priority=priority,
            due_date=due_date
        )

        if updated:
            return {
                "status": "updated",
                "task_id": task_id,
                "message": "Task එක සාර්ථකව update කළා."
            }

        return {
            "status": "error",
            "message": "Update කිරීමට වෙනසක් ලබාදී නැහැ."
        }

    except Exception as e:
        print(f"[Task Update] Failed: {e}")

        return {
            "status": "error",
            "message": "Task එක update කිරීමේදී ගැටලුවක් ඇති වුණා."
        }


def complete_task_command(task_id: int) -> dict:
    """Mark a task as completed."""

    task = get_task(task_id)

    if not task:
        return {
            "status": "not_found",
            "message": "ඒ Task එක හමු වුණේ නැහැ."
        }

    try:
        updated = update_task(
            task_id=task_id,
            status="completed"
        )

        if updated:
            return {
                "status": "completed",
                "task_id": task_id,
                "message": "Task එක සම්පූර්ණ කළා!"
            }

        return {
            "status": "error",
            "message": "Task එක complete කරන්න බැරි වුණා."
        }

    except Exception as e:
        print(f"[Task Complete] Failed: {e}")

        return {
            "status": "error",
            "message": "Task එක complete කිරීමේදී ගැටලුවක් ඇති වුණා."
        }

def request_task_deletion(search_term: str) -> dict:
    """Prepare matching tasks for deletion confirmation."""

    if not search_term or not search_term.strip():
        return {
            "status": "clarification_required",
            "message": "Delete කරන්න ඕනේ Task එකේ නම කියන්න."
        }

    tasks = get_tasks(status="all")

    search_words = set(
        re.findall(r"[a-z0-9]+", search_term.lower())
    )

    search_words.update(
        re.findall(r"[\u0D80-\u0DFF]+", search_term)
    )

    matches = []

    for task in tasks:
        title = task["title"].lower()
        description = (task["description"] or "").lower()
        combined_text = f"{title} {description}"

        if search_term.lower() in combined_text:
            matches.append(task)
            continue

        matched_words = sum(
            1 for word in search_words
            if word in combined_text
        )

        if search_words and matched_words / len(search_words) >= 0.5:
            matches.append(task)

    if not matches:
        return {
            "status": "not_found",
            "message": "ඒ Task එක හමු වුණේ නැහැ."
        }

    task_ids = [task["id"] for task in matches]

    save_pending_task_deletion(task_ids)

    return {
        "status": "confirmation_required",
        "tasks": [
            {
                "id": task["id"],
                "title": task["title"],
                "priority": task["priority"],
                "status": task["status"]
            }
            for task in matches
        ],
        "message": (
            f"Tasks {len(matches)} ක් හමු වුණා. "
            "මේවා delete කරන්නද? කරුණාකර තහවුරු කරන්න."
        )
    }


def confirm_task_deletion(confirmed: bool) -> dict:
    """Delete pending tasks only after explicit confirmation."""

    pending_ids = get_pending_task_deletion()

    if not pending_ids:
        return {
            "status": "no_pending_request",
            "message": "තහවුරු කිරීමට pending task deletion request එකක් නැහැ."
        }

    if not confirmed:
        clear_pending_task_deletion()

        return {
            "status": "cancelled",
            "message": "හරි, කිසිම Task එකක් delete කළේ නැහැ."
        }

    deleted_ids = []

    try:
        for task_id in pending_ids:
            if get_task(task_id):
                if delete_task(task_id):
                    deleted_ids.append(task_id)

        clear_pending_task_deletion()

        return {
            "status": "deleted",
            "deleted_ids": deleted_ids,
            "message": f"Tasks {len(deleted_ids)} ක් delete කළා."
        }

    except Exception as e:
        print(f"[Task Delete] Failed: {e}")

        return {
            "status": "error",
            "message": "Task delete කිරීමේදී ගැටලුවක් ඇති වුණා."
        }