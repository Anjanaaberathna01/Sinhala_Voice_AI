import json
from pathlib import Path

from backend.services.file_security_service import validate_path
from backend.llm_service import generate_auxiliary_reply
from backend.services.file_service import (
    list_folder_contents,
    get_folder_info,
    open_folder,
    search_files,
    open_file,
    create_file,
    read_file,
    append_to_file,
    rename_file,
    rename_folder,
    copy_file,
    move_file,
    copy_folder,
    move_folder,
    delete_file,
    delete_folder
)

# Store the pending delete action temporarily.
pending_file_action = None


def detect_confirmation(user_message: str) -> str:
    """
    Detect whether the user confirms or cancels
    a pending file operation.
    """

    message = user_message.strip().lower()

    yes_words = [
        "yes",
        "yeah",
        "confirm",
        "okay",
        "ok",
        "do it",
        "ඔව්",
        "හරි",
        "කරන්න",
        "ow",
        "ow machan",
        "hari machan",
        "hari",
        "ela",
        "karanna"
    ]

    no_words = [
        "no",
        "cancel",
        "don't",
        "stop",
        "නැහැ",
        "නෑ",
        "එපා",
        "අවලංගු කරන්න",
        "na",
        "nae",
        "epa",
        "ehema epa",
        "ehema karanna epa",
        "e karanna epa"
    ]

    if message in yes_words:
        return "confirm"

    if message in no_words:
        return "cancel"

    return "unknown"

FILE_COMMAND_SYSTEM = """
You are a file and folder command classifier
for a multilingual personal voice assistant named ARIA.

Understand:
- Sinhala
- Singlish (Romanized Sinhala)
- English
- Mixed Sinhala-English

Identify the user's file or folder command.

Supported intents:
- list_folder
- folder_info
- open_folder
- search_files
- open_file
- create_file
- read_file
- append_file
- rename_file
- rename_folder
- copy_file
- move_file
- copy_folder
- move_folder
- delete_file
- delete_folder
- none

Return ONLY valid JSON.

JSON format:
{
    "intent": "intent_name",
    "path": "",
    "destination": "",
    "name": "",
    "query": "",
    "content": ""
}

Rules:
- path: The source file or folder path.
- destination: Destination folder path for copy or move.
- name: New file or folder name.
- query: Search keyword.
- content: Text to write or append.
- Never invent file paths.
- If a required path is missing, use an empty string.
- If the user is having a normal conversation, use intent "none".
"""


def detect_file_command(user_message: str) -> dict:
    """
    Identify file and folder commands using the local AI model.
    """

    prompt = f"""
    Analyze this user message and identify the file command.

    User message: {user_message}

    Return only valid JSON.
    """

    response = generate_auxiliary_reply(
        prompt,
        FILE_COMMAND_SYSTEM
    )

    try:
        cleaned_response = response.strip()

        if cleaned_response.startswith("```"):
            cleaned_response = cleaned_response.replace(
                "```json", ""
            ).replace("```", "").strip()

        result = json.loads(cleaned_response)

        return {
            "intent": result.get("intent", "none"),
            "path": result.get("path", ""),
            "destination": result.get("destination", ""),
            "name": result.get("name", ""),
            "query": result.get("query", ""),
            "content": result.get("content", "")
        }

    except (json.JSONDecodeError, TypeError):
        return {
            "intent": "none",
            "path": "",
            "destination": "",
            "name": "",
            "query": "",
            "content": ""
        }


def handle_file_command(user_message: str) -> dict:
    """
    Handle file and folder commands through ARIA.
    Supports confirmation for delete and move operations.
    """

    global pending_file_action

    # Handle an existing pending operation.
    if pending_file_action is not None:

        confirmation = detect_confirmation(user_message)

        if confirmation == "cancel":
            pending_file_action = None

            return {
                "status": "cancelled",
                "message": "File operation cancelled."
            }

        if confirmation == "confirm":

            action = pending_file_action
            pending_file_action = None

            try:
                # Recheck source permission.
                source_access = validate_path(
                    action["path"],
                    must_exist=True
                )

                if source_access.get("status") != "success":
                    return source_access

                source_path = source_access["path"]
                intent = action["intent"]

                # Delete operations.
                if intent == "delete_file":

                    if not Path(source_path).is_file():
                        return {
                            "status": "error",
                            "message": "The requested path is not a file."
                        }

                    result = delete_file(source_path)

                elif intent == "delete_folder":

                    if not Path(source_path).is_dir():
                        return {
                            "status": "error",
                            "message": "The requested path is not a folder."
                        }

                    result = delete_folder(source_path)

                # Move operations.
                elif intent in ("move_file", "move_folder"):

                    destination_access = validate_path(
                        action["destination"],
                        must_exist=True
                    )

                    if destination_access.get("status") != "success":
                        return destination_access

                    destination = destination_access["path"]

                    if not Path(destination).is_dir():
                        return {
                            "status": "error",
                            "message": "Destination must be an existing folder."
                        }

                    if intent == "move_file":

                        if not Path(source_path).is_file():
                            return {
                                "status": "error",
                                "message": "The requested source is not a file."
                            }

                        result = move_file(
                            source_path,
                            destination
                        )

                    else:

                        if not Path(source_path).is_dir():
                            return {
                                "status": "error",
                                "message": "The requested source is not a folder."
                            }

                        result = move_folder(
                            source_path,
                            destination
                        )

                else:
                    return {
                        "status": "error",
                        "message": "Unsupported pending operation."
                    }

                return {
                    "status": result.get("status", "error"),
                    "intent": intent,
                    "result": result
                }

            except Exception as e:
                return {
                    "status": "error",
                    "message": "Confirmed operation failed.",
                    "details": str(e)
                }

        return {
            "status": "confirmation_required",
            "message": "Please confirm or cancel the pending operation."
        }

    # Detect a new file command.
    command = detect_file_command(user_message)

    intent = command["intent"]
    path = command["path"]
    destination = command["destination"]
    name = command["name"]
    query = command["query"]
    content = command["content"]

    if intent == "none":
        return {
            "status": "ignored",
            "intent": "none",
            "message": "No file command detected."
        }

    try:

        if intent == "list_folder":
            result = list_folder_contents(path)

        elif intent == "folder_info":
            result = get_folder_info(path)

        elif intent == "open_folder":
            result = open_folder(path)

        elif intent == "search_files":
            result = search_files(path, query)

        elif intent == "open_file":
            result = open_file(path)

        elif intent == "create_file":
            result = create_file(path, name, content)

        elif intent == "read_file":
            result = read_file(path)

        elif intent == "append_file":
            result = append_to_file(path, content)

        elif intent == "rename_file":
            result = rename_file(path, name)

        elif intent == "rename_folder":
            result = rename_folder(path, name)

        elif intent == "copy_file":
            result = copy_file(path, destination)

        elif intent == "copy_folder":
            result = copy_folder(path, destination)

        # Request confirmation before moving.
        elif intent in ("move_file", "move_folder"):

            source_access = validate_path(
                path,
                must_exist=True
            )

            if source_access.get("status") != "success":
                return source_access

            destination_access = validate_path(
                destination,
                must_exist=True
            )

            if destination_access.get("status") != "success":
                return destination_access

            source_path = source_access["path"]
            destination_path = destination_access["path"]

            if not Path(destination_path).is_dir():
                return {
                    "status": "error",
                    "message": "Destination must be an existing folder."
                }

            if intent == "move_file" and not Path(source_path).is_file():
                return {
                    "status": "error",
                    "message": "The requested source is not a file."
                }

            if intent == "move_folder" and not Path(source_path).is_dir():
                return {
                    "status": "error",
                    "message": "The requested source is not a folder."
                }

            pending_file_action = {
                "intent": intent,
                "path": source_path,
                "destination": destination_path
            }

            return {
                "status": "confirmation_required",
                "intent": intent,
                "path": source_path,
                "destination": destination_path,
                "message": "Please confirm before moving."
            }

        # Request confirmation before deleting.
        elif intent in ("delete_file", "delete_folder"):

            access = validate_path(
                path,
                must_exist=True
            )

            if access.get("status") != "success":
                return access

            source_path = access["path"]

            if intent == "delete_file" and not Path(source_path).is_file():
                return {
                    "status": "error",
                    "message": "The requested path is not a file."
                }

            if intent == "delete_folder" and not Path(source_path).is_dir():
                return {
                    "status": "error",
                    "message": "The requested path is not a folder."
                }

            pending_file_action = {
                "intent": intent,
                "path": source_path
            }

            return {
                "status": "confirmation_required",
                "intent": intent,
                "path": source_path,
                "message": "Please confirm before deleting."
            }

        else:
            return {
                "status": "ignored",
                "intent": intent,
                "message": "Unsupported file command."
            }

        return {
            "status": result.get("status", "error"),
            "intent": intent,
            "result": result
        }

    except Exception as e:
        return {
            "status": "error",
            "intent": intent,
            "message": "File operation failed.",
            "details": str(e)
        }
