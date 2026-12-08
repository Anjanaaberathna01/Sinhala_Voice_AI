
import asyncio

from winsdk.windows.devices.radios import (
    Radio,
    RadioKind,
    RadioState
)

from backend.services.permission_service import has_permission


def run_async(coroutine):
    """Run an asynchronous Windows Radio API operation."""
    return asyncio.run(coroutine)


async def get_bluetooth_radio():
    """Find the Windows Bluetooth radio."""

    radios = await Radio.get_radios_async()

    for radio in radios:
        if radio.kind == RadioKind.BLUETOOTH:
            return radio

    return None


def get_bluetooth_status():
    """Get the current Bluetooth radio status."""

    if not has_permission("bluetooth_control"):
        return {
            "status": "permission_required",
            "message": "Bluetooth control permission has not been granted."
        }

    try:
        async def check():
            radio = await get_bluetooth_radio()

            if radio is None:
                return None

            return radio.state

        state = run_async(check())

        if state is None:
            return {
                "status": "error",
                "message": "Bluetooth radio not found."
            }

        return {
            "status": "success",
            "bluetooth_status": (
                "ON" if state == RadioState.ON else "OFF"
            )
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Unable to get Bluetooth status.",
            "details": str(e)
        }


def set_bluetooth_state(target_state):
    """Turn Bluetooth radio ON or OFF."""

    if not has_permission("bluetooth_control"):
        return {
            "status": "permission_required",
            "message": "Bluetooth control permission has not been granted."
        }

    try:
        async def change_state():
            radio = await get_bluetooth_radio()

            if radio is None:
                return {
                    "status": "error",
                    "message": "Bluetooth radio not found."
                }

            if target_state not in {RadioState.ON, RadioState.OFF}:
                return {
                    "status": "error",
                    "message": "Invalid Bluetooth target state."
                }
            if target_state not in {RadioState.ON, RadioState.OFF}:
                return {
                    "status": "error",
                    "message": "Invalid Bluetooth target state."
                }

            result = await radio.set_state_async(target_state)

            if result.name != "ALLOWED":
                return {
                    "status": "error",
                    "message": "Windows did not allow the Bluetooth state change.",
                    "access_status": result.name
                }

            actual_state = radio.state

            if actual_state != target_state:
                return {
                    "status": "error",
                    "message": "Bluetooth state change could not be verified.",
                    "actual_status": actual_state.name
                }

            return {
                "status": "success",
                "bluetooth_status": (
                    "ON" if actual_state == RadioState.ON else "OFF"
                ),
                "verified": True
            }
        
        return run_async(change_state())

    except Exception as e:
                    return {
                        "status": "error",
                        "message": "Bluetooth control failed.",
                        "details": str(e)
                    }


def turn_bluetooth_on():
    return set_bluetooth_state(RadioState.ON)


def turn_bluetooth_off():
    return set_bluetooth_state(RadioState.OFF)
