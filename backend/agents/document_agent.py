
import json

from backend.llm_service import generate_auxiliary_reply
from backend.documents.document_reader import read_document
from backend.documents.document_summary import summarize_document


DOCUMENT_COMMAND_SYSTEM = """
You are ARIA's document command classifier.

Understand:
- Sinhala
- Singlish (Romanized Sinhala)
- English
- Mixed Sinhala-English

Supported intents:
- read_document
- summarize_document
- none

Return ONLY valid JSON.

Format:
{
    "intent": "intent_name",
    "file_path": "",
    "detail": "normal",
    "output_language": "auto"
}

Rules:
- read_document: User wants to read or extract text from a document.
- summarize_document: User wants a document summary.
- file_path: Use only a path explicitly provided by the user.
- Never invent file paths.
- detail can be short, normal, or detailed.
- output_language defaults to auto.
- Only change output_language if the user explicitly requests
  a different summary language or translation.
- The language of the voice command must not determine
  the summary language.
- If the intent is unclear, use none.
"""


def detect_document_command(user_message: str) -> dict:
    prompt = f"""
Analyze this user message and identify the document command.

User message: {user_message}

Return only valid JSON.
"""

    try:
        response = generate_auxiliary_reply(
            prompt,
            DOCUMENT_COMMAND_SYSTEM
        )

        cleaned_response = response.strip()

        if cleaned_response.startswith("```"):
            cleaned_response = cleaned_response.replace(
                "```json", ""
            ).replace("```", "").strip()

        result = json.loads(cleaned_response)

        return {
            "intent": result.get("intent", "none"),
            "file_path": result.get("file_path", ""),
            "detail": result.get("detail", "normal"),
            "output_language": result.get(
                "output_language", "auto"
            )
        }

    except Exception:
        return {
            "intent": "none",
            "file_path": "",
            "detail": "normal",
            "output_language": "auto"
        }


def handle_document_command(user_message: str) -> dict:
    command = detect_document_command(user_message)

    intent = command["intent"]
    file_path = command["file_path"]

    if intent == "none":
        return {
            "status": "ignored",
            "intent": "none",
            "message": "No document command detected."
        }

    if not file_path:
        return {
            "status": "path_required",
            "intent": intent,
            "message": "Please specify the document or select a file."
        }

    document_result = read_document(file_path)

    if document_result.get("status") != "success":
        return {
            "status": "error",
            "intent": intent,
            "result": document_result
        }

    if intent == "read_document":
        return {
            "status": "success",
            "intent": intent,
            "file_name": document_result["file_name"],
            "text": document_result["text"]
        }

    if intent == "summarize_document":
        summary_result = summarize_document(
            document_result["text"],
            language=command["output_language"],
            detail=command["detail"]
        )

        return {
            "status": summary_result.get("status", "error"),
            "intent": intent,
            "file_name": document_result["file_name"],
            "result": summary_result
        }

    return {
        "status": "ignored",
        "intent": "none",
        "message": "Unsupported document command."
    }
