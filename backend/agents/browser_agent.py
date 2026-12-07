
import json
import webbrowser

from urllib.parse import quote_plus
from backend.llm_service import generate_auxiliary_reply


BROWSER_COMMAND_SYSTEM = """
You are a browser command classifier for a multilingual
personal voice assistant named ARIA.

Understand:
- Sinhala
- Singlish (Romanized Sinhala)
- English
- Mixed Sinhala-English

Identify these intents:

1. open_website
   Open a specific website or URL.

2. google_search
   Search something using Google.

3. open_url
   Open an exact URL provided by the user.

4. none
   Not a browser command.

Return ONLY valid JSON.

JSON format:
{
    "intent": "open_website",
    "query": "example",
    "url": ""
}

Rules:
- Extract the website name or search query accurately.
- For open_url, return the exact URL.
- Do not invent URLs.
- If the user asks a normal question, return intent none.
- Do not include markdown or explanations.
"""


def detect_browser_command(user_message: str) -> dict:
    """
    Detect browser commands using the LLM.
    Supports Sinhala, Singlish and English.
    """

    try:
        response = generate_auxiliary_reply(
            user_message,
            BROWSER_COMMAND_SYSTEM
        )

        cleaned_response = response.strip()

        if cleaned_response.startswith("```"):
            cleaned_response = (
                cleaned_response
                .replace("```json", "")
                .replace("```", "")
                .strip()
            )

        result = json.loads(cleaned_response)

        return {
            "intent": result.get("intent", "none"),
            "query": result.get("query", ""),
            "url": result.get("url", "")
        }

    except Exception as e:
        return {
            "intent": "none",
            "query": "",
            "url": "",
            "error": str(e)
        }


def open_website(website_name: str) -> dict:
    """
    Open a website using the default browser.
    """

    if not website_name or not website_name.strip():
        return {
            "status": "error",
            "message": "Website name cannot be empty."
        }

    website_name = website_name.strip()

    known_websites = {
        "youtube": "https://www.youtube.com",
        "google": "https://www.google.com",
        "facebook": "https://www.facebook.com",
        "instagram": "https://www.instagram.com",
        "gmail": "https://mail.google.com",
        "github": "https://github.com",
        "wikipedia": "https://www.wikipedia.org"
    }

    website_key = website_name.lower()

    if website_key in known_websites:
        url = known_websites[website_key]
    else:
        return {
            "status": "error",
            "message": "Website is not in the supported website list.",
            "website": website_name
        }

    try:
        opened = webbrowser.open(url)

        if not opened:
            return {
                "status": "error",
                "message": "Could not open the website.",
                "url": url
            }

        return {
            "status": "success",
            "message": "Website opened successfully.",
            "website": website_name,
            "url": url
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Website opening failed.",
            "details": str(e)
        }


def google_search(query: str) -> dict:
    """
    Search Google using the default browser.
    """

    if not query or not query.strip():
        return {
            "status": "error",
            "message": "Search query cannot be empty."
        }

    query = query.strip()

    try:
        search_url = (
            "https://www.google.com/search?q="
            + quote_plus(query)
        )

        opened = webbrowser.open(search_url)

        if not opened:
            return {
                "status": "error",
                "message": "Could not open Google search.",
                "query": query
            }

        return {
            "status": "success",
            "message": "Google search opened successfully.",
            "query": query,
            "url": search_url
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Google search failed.",
            "details": str(e)
        }


def open_url(url: str) -> dict:
    """
    Open a user-provided HTTP or HTTPS URL.
    """

    if not url or not url.strip():
        return {
            "status": "error",
            "message": "URL cannot be empty."
        }

    url = url.strip()

    # Add HTTPS if the user omitted the scheme.
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    from urllib.parse import urlparse

    parsed_url = urlparse(url)

    if (
        parsed_url.scheme not in ("http", "https")
        or not parsed_url.hostname
        or " " in parsed_url.netloc
    ):
        return {
            "status": "error",
            "message": "Invalid website URL."
        }

    try:
        opened = webbrowser.open(url)

        if not opened:
            return {
                "status": "error",
                "message": "Could not open the URL.",
                "url": url
            }

        return {
            "status": "success",
            "message": "URL opened successfully.",
            "url": url
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "URL opening failed.",
            "details": str(e)
        }


def handle_browser_command(user_message: str) -> dict:
    """
    Handle browser commands through ARIA.
    """

    command = detect_browser_command(user_message)

    intent = command["intent"]
    query = command["query"]
    url = command["url"]

    if intent == "none":
        return {
            "status": "ignored",
            "intent": "none",
            "message": "No browser command detected."
        }

    try:
        if intent == "google_search":
            result = google_search(query)

        elif intent == "open_website":
            result = open_website(query)

        elif intent == "open_url":
            result = open_url(url)

        else:
            return {
                "status": "error",
                "message": "Unsupported browser command.",
                "intent": intent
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
            "message": "Browser command failed.",
            "details": str(e)
        }
