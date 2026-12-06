
import webbrowser
from urllib.parse import quote_plus

from backend.llm_service import generate_auxiliary_reply


YOUTUBE_COMMAND_SYSTEM = """
You are a YouTube command classifier for a multilingual
personal voice assistant.

Understand:
- Sinhala
- Singlish (Romanized Sinhala)
- English
- Mixed Sinhala-English

Identify whether the user wants to search YouTube.

Return JSON only:

{
    "intent": "search",
    "query": "search keywords"
}

Rules:
- Extract only the actual YouTube search keywords.
- Remove phrases such as search, find, hoyala denna,
  hoyanna, balanna, and YouTube.
- Preserve the user's requested topic or song name.
- If the user is not requesting a YouTube action, return:
  {"intent": "none", "query": ""}
- Never invent a search query.
"""


def detect_youtube_command(user_message: str) -> dict:
    """Detect YouTube commands in Sinhala, Singlish or English."""

    if not user_message.strip():
        return {"intent": "none", "query": ""}

    try:
        response = generate_auxiliary_reply(
            prompt=user_message,
            system_instruction=YOUTUBE_COMMAND_SYSTEM
        )

        import json
        import re

        cleaned = response.strip()
        cleaned = re.sub(r"^```(?:json)?", "", cleaned)
        cleaned = re.sub(r"```$", "", cleaned).strip()

        result = json.loads(cleaned)

        intent = result.get("intent", "none")
        query = result.get("query", "").strip()

        if intent != "search" or not query:
            return {"intent": "none", "query": ""}

        return {
            "intent": "search",
            "query": query
        }

    except Exception as e:
        print(f"YouTube command detection error: {e}")
        return {"intent": "none", "query": ""}


def search_youtube(user_message: str) -> dict:
    """Search YouTube using a natural-language command."""

    command = detect_youtube_command(user_message)

    if command["intent"] == "none":
        return {
            "status": "ignored",
            "message": "No YouTube search command detected."
        }

    query = command["query"]
    url = f"https://www.youtube.com/results?search_query={quote_plus(query)}"

    try:
        opened = webbrowser.open(url)

        if not opened:
            return {
                "status": "error",
                "query": query,
                "message": "Could not open YouTube in the browser."
            }

        return {
            "status": "success",
            "query": query,
            "url": url,
            "message": f"Searching YouTube for {query}"
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }
