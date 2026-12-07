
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
from backend.services.brightness_service import (
    get_brightness,
    set_brightness,
    brightness_up,
    brightness_down
)
from backend.services.wifi_service import (
    get_wifi_status,
    turn_wifi_on,
    turn_wifi_off
)
from backend.services.bluetooth_service import (
    get_bluetooth_status,
    turn_bluetooth_on,
    turn_bluetooth_off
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
7. get_brightness
8. set_brightness
9. brightness_up
10. brightness_down
11. get_wifi_status
12. turn_wifi_on
13. turn_wifi_off
14. get_bluetooth_status
15. turn_bluetooth_on
16. turn_bluetooth_off
17. none

Rules:
- If user asks current volume, use get_volume.
- If user asks to set volume to a percentage,
  use set_volume and provide the percentage as level.
- If user asks to increase volume, use volume_up.
- If user asks to decrease volume, use volume_down.
- If user asks to mute audio, use mute_volume.
- If user asks to unmute audio, use unmute_volume.
- If command is unrelated, use none.
- If user asks current screen brightness, use get_brightness.
- If user asks to set screen brightness to a percentage,
  use set_brightness and provide the percentage as level.
- If user asks to increase screen brightness, use brightness_up.
- If user asks to decrease screen brightness, use brightness_down.
- If user asks current Wi-Fi status,
  use get_wifi_status.
- If user asks to turn Wi-Fi on or enable Wi-Fi,
  use turn_wifi_on.
- If user asks to turn Wi-Fi off or disable Wi-Fi,
  use turn_wifi_off.
- If user asks current Bluetooth status,
  use get_bluetooth_status.

- If user asks to turn Bluetooth on or enable Bluetooth,
  use turn_bluetooth_on.

- If user asks to turn Bluetooth off or disable Bluetooth,
  use turn_bluetooth_off.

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
            "get_brightness",
            "set_brightness",
            "brightness_up",
            "brightness_down",
            "get_wifi_status",
            "turn_wifi_on",
            "turn_wifi_off",
            "get_bluetooth_status",
            "turn_bluetooth_on",
            "turn_bluetooth_off",
            "none"
        }

        if intent not in valid_intents:
            return {
                "intent": "none",
                "level": None,
                "error": "Invalid Windows control intent."
            }
        
        if intent in {"set_volume", "set_brightness"}:
            if not isinstance(level, int) or isinstance(level, bool):
                return {
                    "intent": "none",
                    "level": None,
                    "error": "Invalid percentage level."
                }

            if not 0 <= level <= 100:
                return {
                    "intent": "none",
                    "level": None,
                    "error": "Percentage must be between 0 and 100."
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

        elif intent == "get_brightness":
            result = get_brightness()

        elif intent == "set_brightness":
            result = set_brightness(level)

        elif intent == "brightness_up":
            result = brightness_up()

        elif intent == "brightness_down":
            result = brightness_down()

        elif intent == "get_wifi_status":
            result = get_wifi_status()

        elif intent == "turn_wifi_on":
            result = turn_wifi_on()

        elif intent == "turn_wifi_off":
            result = turn_wifi_off()

        elif intent == "get_bluetooth_status":
            result = get_bluetooth_status()

        elif intent == "turn_bluetooth_on":
            result = turn_bluetooth_on()
            
        elif intent == "turn_bluetooth_off":
            result = turn_bluetooth_off()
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
