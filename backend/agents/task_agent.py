
from backend.task_command_service import (
    detect_task_command,
    create_task_command,
    retrieve_tasks_command,
    generate_task_summary,
    update_task_by_name,
    complete_task_by_name,
    request_task_deletion,
    confirm_task_deletion,
)


def handle_task_command(user_message: str) -> dict:
    """
    Handle a task-related user command.

    This adapter reuses the existing Task Command Service.
    """

    task_command = detect_task_command(user_message)
    intent = task_command.get("intent", "none")

    if intent == "none":
        return {
            "status": "ignored",
            "intent": "none",
            "message": ""
        }

    if intent == "create":
        result = create_task_command(
            title=task_command["task_title"],
            priority=task_command["priority"],
            due_date=task_command["due_date"] or None
        )

    elif intent == "retrieve":
        result = retrieve_tasks_command(
            task_command["status"]
        )

        if result["status"] == "success":
            result["message"] = generate_task_summary(
                user_message,
                result["tasks"]
            )

    elif intent == "update":
        result = update_task_by_name(
            search_term=task_command["search_term"],
            title=task_command["task_title"] or None,
            priority=task_command["priority"] or None,
            due_date=task_command["due_date"] or None
        )

    elif intent == "complete":
        result = complete_task_by_name(
            task_command["search_term"]
        )

    elif intent == "delete":
        result = request_task_deletion(
            task_command["search_term"]
        )

    elif intent == "confirm":
        result = confirm_task_deletion(True)

    elif intent == "cancel":
        result = confirm_task_deletion(False)

    else:
        return {
            "status": "ignored",
            "intent": intent,
            "message": ""
        }

    return {
        "status": result.get("status", "success"),
        "intent": intent,
        "message": result.get("message", ""),
        "result": result
    }
