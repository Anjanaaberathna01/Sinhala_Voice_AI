
import json

from backend.llm_service import generate_auxiliary_reply

from backend.services.volume_service import (
    get_volume,
    set_volume,
    mute_volume,
    unmute_volume,
    volume_up,
    volume_down
)


WINDOWS_CONTROL_SYSTEM = """
You are a Windows control command classifier
for a multilingual personal voice assistant named ARIA.

Understand:
- Sinhala
- Singlish (Romanized Sinhala)
- English
- Mixed Sinhala-English

Identify these intents:

1. get_volume
2. set_volume
3. volume_up
4. volume_down
5. mute_volume
6. unmute_volume
7. none

Rules:
- If user asks current volume, use get_volume.
- If user asks to set volume to a percentage,
  use set_volume and provide the percentage as level.
- If user asks to increase volume, use volume_up.
- If user asks to decrease volume, use volume_down.
- If user asks to mute audio, use mute_volume.
- If user asks to unmute audio, use unmute_volume.
- If command is unrelated, use none.

Return ONLY valid JSON.

Format:
{
    "intent": "set_volume",
    "level": 50
}

For commands without a level, use:
{
    "intent": "get_volume",
    "level": null
}
"""


def detect_windows_control_command(user_message: str) -> dict:
    """
    Detect Windows control commands using the LLM.
    """

    try:
        response = generate_auxiliary_reply(
            user_message,
            WINDOWS_CONTROL_SYSTEM
        )

        response = response.strip()

        if response.startswith("```"):
            response = response.replace("```json", "")
            response = response.replace("```", "")
            response = response.strip()

        command = json.loads(response)

        intent = command.get("intent", "none")
        level = command.get("level")

        valid_intents = {
            "get_volume",
            "set_volume",
            "volume_up",
            "volume_down",
            "mute_volume",
            "unmute_volume",
            "none"
        }

        if intent not in valid_intents:
            return {
                "intent": "none",
                "level": None,
                "error": "Invalid Windows control intent."
            }

        if intent == "set_volume":
            if not isinstance(level, int) or isinstance(level, bool):
                return {
                    "intent": "none",
                    "level": None,
                    "error": "Invalid volume level."
                }

            if not 0 <= level <= 100:
                return {
                    "intent": "none",
                    "level": None,
                    "error": "Volume must be between 0 and 100."
                }

        return {
            "intent": intent,
            "level": level
        }

    except Exception as e:
        return {
            "intent": "none",
            "level": None,
            "error": str(e)
        }


def handle_windows_control_command(user_message: str) -> dict:
    """
    Detect and execute Windows volume control commands.
    """

    command = detect_windows_control_command(user_message)

    intent = command["intent"]
    level = command["level"]

    if intent == "none":
        return {
            "status": "ignored",
            "intent": "none",
            "message": "No Windows control command detected."
        }

    try:
        if intent == "get_volume":
            result = get_volume()

        elif intent == "set_volume":
            result = set_volume(level)

        elif intent == "mute_volume":
            result = mute_volume()

        elif intent == "unmute_volume":
            result = unmute_volume()
       
        elif intent == "volume_up":
            result = volume_up()
        
        elif intent == "volume_down":
            result = volume_down()

        else:
            return {
                "status": "error",
                "message": "Unsupported Windows control command."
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
            "message": "Windows control command failed.",
            "details": str(e)
        }
