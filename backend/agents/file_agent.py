import json
from pathlib import Path

from backend.services.file_security_service import validate_path
from backend.llm_service import generate_auxiliary_reply
from backend.services.file_service import (
    list_folder_contents,
    list_all_authorized_files,
    get_folder_info,
    open_folder,
    search_all_authorized_folders,
    search_file_content,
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
    delete_folder,
    find_and_open_file,
    find_and_open_folder
)

# Store the pending delete action temporarily.
pending_file_action = None
# Store multiple search results temporarily.
pending_file_selection = None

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

def handle_file_selection(user_message: str) -> dict:
    """
    Handle selection of a file or folder
    from multiple search results.
    """

    global pending_file_selection

    if pending_file_selection is None:
        return {
            "status": "ignored",
            "message": "No pending file selection."
        }

    message = user_message.strip()

    if message.lower() in ("cancel", "no", "epa", "na", "නෑ", "එපා"):
        pending_file_selection = None

        return {
            "status": "cancelled",
            "message": "File selection cancelled."
        }

    if not message.isdigit():
        return {
            "status": "selection_required",
            "message": "Please enter a valid result number."
        }

    selected_number = int(message)

    results = pending_file_selection["results"]

    if selected_number < 1 or selected_number > len(results):
        return {
            "status": "selection_required",
            "message": "Invalid selection number.",
            "total_available": len(results)
        }

    selected_item = results[selected_number - 1]

    pending_file_selection = None

    if selected_item["type"] == "file":
        result = open_file(selected_item["path"])
    else:
        result = open_folder(selected_item["path"])

    return {
        "status": result.get("status", "error"),
        "intent": "open_selected_item",
        "selected": selected_item,
        "result": result
    }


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
- list_all_authorized_files
- folder_info
- open_folder
- search_files
- search_file_content
- find_open_file
- find_open_folder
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
- find_and_open_file
- find_and_open_folder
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
- If the user is asking about a file or folder, but the intent is unclear, use intent "none".
- find_and_open_file: Search all authorized folders for a file using query.
- find_and_open_folder: Search all authorized folders for a folder using query.
- If the user is asking to open a file or folder, but the path is not provided, use find_and_open_file or find_and_open_folder with the query.
- find_and_open_file: Search all authorized folders for a file using query.
- find_and_open_folder: Search all authorized folders for a folder using query.
- search_file_content: Search for specific text inside files.
- For search_file_content, path must contain the folder path to search.
- For search_file_content, query must contain the exact text or keyword to find inside files.
- Use search_file_content when the user asks to find text, words, or information inside file contents.
- Do not use search_files when the user wants to search inside file contents.
- Do not use search_file_content when the user only wants to search file names.
- If the user says search inside files, search file contents, find words written inside a file, or find text in documents, ALWAYS use search_file_content.
- search_file_content is different from search_files.
- search_files searches only file and folder names.
- search_file_content searches text written inside supported files.
- When the user asks to search inside file contents, never use search_files.
- list_authorized_files: List files and subfolders from all active authorized folders.
- Use list_authorized_files when the user asks to list, show, or view all files in authorized folders.
- Examples: "List my authorized files", "mage authorized folders wala files tika pennanna", "mage permission dunnu folders wala files list karanna".
- For list_authorized_files, path, destination, name, query, and content must be empty strings.
- Do not use list_folder when the user asks to list all authorized folders.
- list_all_authorized_files: List files and subfolders from all active authorized folders.
- Use list_all_authorized_files when the user asks to list, show, or view all files in authorized folders.
- Examples: "List my authorized files", "mage authorized folders wala files tika pennanna", "mage permission dunnu folders wala files list karanna".
- For list_all_authorized_files, path, destination, name, query, and content must be empty strings.
- Do not use list_folder when the user asks to list all authorized folders.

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
    global pending_file_selection

    # Handle an existing multiple-result selection first.
    if pending_file_selection is not None:
        return handle_file_selection(user_message)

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

        if intent == "list_all_authorized_files":
            result = list_all_authorized_files()

        elif intent == "list_folder":
            result = list_folder_contents(path)

        elif intent == "folder_info":
            result = get_folder_info(path)

        elif intent == "open_folder":
            result = open_folder(path)

        elif intent == "search_files":
            result = search_files(path, query)

        elif intent == "search_file_content":
            result = search_file_content(path, query)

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

        elif intent in (
                "find_open_file",
                "find_open_folder",
                "find_and_open_file",
                "find_and_open_folder"
            ):

            search_result = search_all_authorized_folders(query)

            if search_result["status"] != "success":
                return search_result

            expected_type = (
                "file"
                if intent in ("find_open_file", "find_and_open_file")
                else "folder"
            )
            matching_results = [
                item
                for item in search_result["results"]
                if item["type"] == expected_type
            ]

            if not matching_results:
                return {
                    "status": "not_found",
                    "intent": intent,
                    "message": "No matching item found.",
                    "query": query
                }

            if len(matching_results) > 1:

                pending_file_selection = {
                    "intent": intent,
                    "results": matching_results
                }

                return {
                    "status": "multiple_found",
                    "intent": intent,
                    "total_found": len(matching_results),
                    "message": "Multiple results found. Please select one.",
                    "results": [
                        {
                            "number": index + 1,
                            "name": item["name"],
                            "path": item["path"],
                            "type": item["type"]
                        }
                        for index, item in enumerate(matching_results)
                    ]
                }

            selected_item = matching_results[0]

            if expected_type == "file":
                result = open_file(selected_item["path"])
            else:
                result = open_folder(selected_item["path"])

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
