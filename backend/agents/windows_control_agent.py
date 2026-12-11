
import json
from datetime import datetime
from backend.llm_service import generate_auxiliary_reply
from backend.services.cpu_service import get_cpu_info
from backend.services.ram_service import get_ram_info
from backend.services.disk_service import get_disk_info
from backend.services.screenshot_service import capture_screenshot
from backend.services.system_info_service import get_system_info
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
    get_wifi_connection_status,
    turn_wifi_on,
    turn_wifi_off
)
from backend.services.bluetooth_service import (
    get_bluetooth_status,
    turn_bluetooth_on,
    turn_bluetooth_off
)
from backend.services.power_service import (
    shutdown_pc,
    restart_pc,
    sleep_pc,
    hibernate_pc,
    lock_pc,
    sign_out_pc
)
from backend.services.battery_service import get_battery_info

# Store a Windows power action awaiting user confirmation.
pending_power_action = None


def detect_power_confirmation(user_message: str) -> str:
    """Detect confirmation or cancellation of a pending power action."""

    message = user_message.strip().lower()

    yes_words = {
        "yes", "yeah", "yep", "confirm", "okay", "ok",
        "do it", "yes do it", "ow", "ow machan",
        "hari", "hari karanna", "ela", "karanna",
        "ඔව්", "හරි", "කරන්න", "එකඟයි"
    }

    no_words = {
        "no", "cancel", "stop", "don't", "dont",
        "epa", "na", "eppa", "epa karanna",
        "naha", "næ", "නැහැ", "නෑ", "එපා"
    }

    if message in yes_words:
        return "confirm"

    if message in no_words:
        return "cancel"

    return "unknown"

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
12. get_wifi_connection_status
13. turn_wifi_on
14. turn_wifi_off
15. get_bluetooth_status
16. turn_bluetooth_on
17. turn_bluetooth_off
18. shutdown_pc
19. restart_pc
20. sleep_pc
21. hibernate_pc
22. lock_pc
23. sign_out_pc
24. get_battery_info
25. get_cpu_info
26. get_ram_info
27. get_disk_info
28. get_system_info
29. capture_screenshot
30. none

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
- If user asks current Wi-Fi connection status,
  use get_wifi_connection_status.
- If user asks current Wi-Fi status,
  use get_wifi_status.
- If user asks whether Wi-Fi is connected to a network,
  use get_wifi_connection_status.
- If user asks to turn Wi-Fi on or enable Wi-Fi,
  use turn_wifi_on.
- If user asks to turn Wi-Fi off or disable Wi-Fi,
  use turn_wifi_off.
- If user asks current Bluetooth status,
  use get_bluetooth_status.
- If the user asks about RAM, memory usage,
  total memory, used memory, or available memory,
  use get_ram_info.
- If user asks to turn Bluetooth on or enable Bluetooth,
  use turn_bluetooth_on.

- If user asks to turn Bluetooth off or disable Bluetooth,
  use turn_bluetooth_off.
- If user asks to shut down the computer,
  use shutdown_pc.

- If user asks to restart the computer,
  use restart_pc.

- If user asks to put the computer to sleep,
  use sleep_pc.

- If user asks to hibernate the computer,
  use hibernate_pc.

- If user asks to lock the computer,
  use lock_pc.

- If user asks to sign out or log off,
  use sign_out_pc.
- If user asks for battery percentage or charging status,
  use get_battery_info.
- If the user asks about CPU name, CPU model,
  CPU usage, CPU cores, or CPU frequency,
  use get_cpu_info.

- If the user asks about disk space, storage capacity,
  available storage, used storage, or disk usage,
  use get_disk_info.

- If the user asks about a specific drive such as C:, D: or E:,
  use get_disk_info.

- Understand these requests in Sinhala, Singlish,
  English, and mixed Sinhala-English.
- If the user asks about computer information,
  system information, Windows version, build number,
  computer name, manufacturer, laptop model,
  processor architecture, Python version, or system uptime,
  use get_system_info.

- Understand these requests in Sinhala, Singlish,
  English, and mixed Sinhala-English.
- If the user asks to take a screenshot,
  capture the screen, or save a screenshot,
  use capture_screenshot.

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
            "get_wifi_connection_status",
            "get_bluetooth_status",
            "turn_bluetooth_on",
            "turn_bluetooth_off",
            "shutdown_pc",
            "restart_pc",
            "sleep_pc",
            "hibernate_pc",
            "lock_pc",
            "sign_out_pc",
            "get_battery_info",
            "get_ram_info",
            "get_cpu_info",
            "get_disk_info",
            "get_system_info",
            "capture_screenshot",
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



WINDOWS_RESPONSE_SYSTEM = """
You are ARIA, a multilingual Windows personal assistant.

LANGUAGE RULES — VERY IMPORTANT:

1. If the original user command is in English,
   respond entirely in natural English.

2. If the original user command is in Sinhala script,
   respond entirely in natural Sinhala script.

3. If the original user command is in Singlish
   (Romanized Sinhala),
   respond in natural Singlish using English letters.

4. If the command mixes Sinhala and English,
   follow the dominant language style used by the user.

5. Never respond in Singlish when the user speaks English.

6. Never respond in English when the user speaks Sinhala.

7. Do not translate the user's command into another language.

RESPONSE RULES:

- Use only the actual Windows service result.
- Never invent values or statuses.
- Clearly explain errors instead of reporting success.
- Keep responses short and natural.
- Make responses suitable for voice output.
- Return only the response text.
- Do not return JSON or explanations.
"""



def generate_windows_control_message(
    user_message: str,
    intent: str,
    result: dict,
    status: str
) -> str:
    """
    Generate a natural response from the actual Windows service result.
    """

    try:
        prompt = f"""
Original user command:
{user_message}

Windows control action:
{intent}

Execution status:
{status}

Actual service result:
{json.dumps(result, ensure_ascii=False, default=str)}

Generate a concise response for the user based strictly
on the actual service result.
"""

        response = generate_auxiliary_reply(
            prompt,
            WINDOWS_RESPONSE_SYSTEM
        )

        if isinstance(response, str) and response.strip():
            return response.strip()

    except Exception:
        pass

    if status == "success":
        return "Windows command completed successfully."

    return "Windows command failed. Please try again."

def handle_windows_control_command(user_message: str) -> dict:
    """
    Detect and execute Windows control commands.
    Power actions require explicit user confirmation.
    """

    global pending_power_action

    # Handle a pending power action first.
    if pending_power_action is not None:

        confirmation = detect_power_confirmation(user_message)

        if confirmation == "cancel":
            cancelled_action = pending_power_action
            pending_power_action = None

            return {
                "status": "cancelled",
                "intent": cancelled_action,
                "message": "Windows power action cancelled."
            }

        if confirmation == "confirm":
            action = pending_power_action
            pending_power_action = None

            power_actions = {
                "shutdown_pc": shutdown_pc,
                "restart_pc": restart_pc,
                "sleep_pc": sleep_pc,
                "hibernate_pc": hibernate_pc,
                "lock_pc": lock_pc,
                "sign_out_pc": sign_out_pc
            }

            try:
                result = power_actions[action]()

                
                execution_status = result.get("status", "error")

                message = generate_windows_control_message(
                    user_message=f"Confirmed Windows power action: {action}",
                    intent=action,
                    result=result,
                    status=execution_status
                )

                return {
                    "status": execution_status,
                    "intent": action,
                    "message": message,
                    "result": result
                }


            except Exception as e:
                return {
                    "status": "error",
                    "intent": action,
                    "message": "Confirmed power action failed.",
                    "details": str(e)
                }

        return {
            "status": "confirmation_required",
            "intent": pending_power_action,
            "message": "Please confirm or cancel the pending power action."
        }

    # Detect a new command.
    command = detect_windows_control_command(user_message)

    intent = command["intent"]
    level = command["level"]

    if intent == "none":
        return {
            "status": "ignored",
            "intent": "none",
            "message": "No Windows control command detected."
        }

    # Power actions must wait for confirmation.
    power_intents = {
        "shutdown_pc",
        "restart_pc",
        "sleep_pc",
        "hibernate_pc",
        "lock_pc",
        "sign_out_pc"
    }

    if intent in power_intents:
        pending_power_action = intent

        return {
            "status": "confirmation_required",
            "intent": intent,
            "message": f"Please confirm before executing {intent}."
        }

    # Execute normal Windows controls.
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

        elif intent == "get_wifi_connection_status":
            result = get_wifi_connection_status()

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

        elif intent == "get_battery_info":
            result = get_battery_info()

        elif intent == "get_cpu_info":
            result = get_cpu_info()

        elif intent == "get_ram_info":
            result = get_ram_info()

        elif intent == "get_disk_info":
            result = get_disk_info()

        elif intent == "get_system_info":
            result = get_system_info()

        elif intent == "capture_screenshot":
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

            save_path = (
                rf"E:\Sinhala_Voice_AI\temp_audio"
                rf"\ARIA_Screenshot_{timestamp}.png"
            )

            result = capture_screenshot(save_path)

        else:
            return {
                "status": "error",
                "message": "Unsupported Windows control command."
            }

        
        execution_status = result.get("status", "error")

        message = generate_windows_control_message(
            user_message=user_message,
            intent=intent,
            result=result,
            status=execution_status
        )

        return {
            "status": execution_status,
            "intent": intent,
            "message": message,
            "result": result
        }


    except Exception as e:
        return {
            "status": "error",
            "intent": intent,
            "message": "Windows control command failed.",
            "details": str(e)
        }