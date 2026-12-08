
from backend.llm_service import generate_auxiliary_reply


SUMMARY_SYSTEM_INSTRUCTION = """
You are ARIA, a multilingual document summarization assistant.

Your task is to summarize the document content provided by the user.

Rules:
1. Understand Sinhala, Singlish, and English documents.
2. Detect the document's original writing style and language.
3. If the document is written in Sinhala script, summarize in Sinhala script.
4. If the document is written in English, summarize in English.
5. If the document is written in Romanized Sinhala (Singlish),
   summarize in natural Singlish using Roman Sinhala letters.
6. The language used in the user's voice command must not
   determine the summary language.
7. Only use a different output language when the user
   explicitly requests translation or a summary in another language.
   
"""


def summarize_document(
    document_text: str,
    language: str = "auto",
    detail: str = "normal"
) -> dict:
    """
    Summarize document text using ARIA's existing LLM service.
    Does not load or modify conversation history.
    """

    if not document_text or not document_text.strip():
        return {
            "status": "error",
            "message": "Document content is empty."
        }

    if len(document_text) > 50000:
        return {
            "status": "error",
            "message": "Document is too large to summarize at once."
        }


    language_instruction = {
        "auto": """
    Detect the primary language of the document.
    Write the summary in exactly the same language as the document.
    Do not translate the document into another language.
    If the document is Sinhala, summarize in Sinhala.
    If the document is English, summarize in English.
    If the document is Singlish, summarize in Singlish.
    """,
        "sinhala": "Write the summary in natural Sinhala.",
        "english": "Write the summary in natural English.",
        "singlish": "Write the summary in natural Singlish using Roman Sinhala letters."
    }


    selected_language = language_instruction.get(
        language.lower(),
        language_instruction["auto"]
    )

    detail_instruction = {
        "short": "Create a short summary with only the most important points.",
        "normal": "Create a balanced summary covering all important information.",
        "detailed": "Create a detailed summary with important sections and explanations."
    }

    selected_detail = detail_instruction.get(
        detail.lower(),
        detail_instruction["normal"]
    )

    prompt = f"""
Summarize the following document.

OUTPUT LANGUAGE:
{selected_language}

SUMMARY DETAIL:
{selected_detail}

DOCUMENT CONTENT:
<document>
{document_text}
</document>
"""

    try:
        summary = generate_auxiliary_reply(
            prompt=prompt,
            system_instruction=SUMMARY_SYSTEM_INSTRUCTION
        )

        if not summary:
            return {
                "status": "error",
                "message": "Could not generate document summary."
            }

        return {
            "status": "success",
            "summary": summary,
            "language": language,
            "detail": detail
        }

    except Exception as e:
        return {
            "status": "error",
            "message": f"Document summarization failed: {str(e)}"
        }
