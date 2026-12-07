
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from comtypes import CLSCTX_ALL
from ctypes import cast, POINTER



def get_volume_interface():
    """
    Get the Windows master audio volume interface.
    """

    devices = AudioUtilities.GetSpeakers()

    volume = devices.EndpointVolume

    return volume



def get_volume() -> dict:
    """Get the current system volume percentage."""

    try:
        volume = get_volume_interface()

        current_volume = volume.GetMasterVolumeLevelScalar()

        return {
            "status": "success",
            "volume": round(current_volume * 100)
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def set_volume(level: int) -> dict:
    """Set system volume to a percentage."""

    try:
        if not 0 <= level <= 100:
            return {
                "status": "error",
                "message": "Volume must be between 0 and 100."
            }

        volume = get_volume_interface()

        volume.SetMasterVolumeLevelScalar(
            level / 100,
            None
        )

        return {
            "status": "success",
            "volume": level
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def mute_volume() -> dict:
    """Mute system audio."""

    try:
        volume = get_volume_interface()
        volume.SetMute(1, None)

        return {
            "status": "success",
            "muted": True
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def unmute_volume() -> dict:
    """Unmute system audio."""

    try:
        volume = get_volume_interface()
        volume.SetMute(0, None)

        return {
            "status": "success",
            "muted": False
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def volume_up(step: int = 10) -> dict:
    """Increase system volume by a percentage step."""

    try:
        if not 1 <= step <= 100:
            return {
                "status": "error",
                "message": "Step must be between 1 and 100."
            }

        volume = get_volume_interface()

        current_volume = volume.GetMasterVolumeLevelScalar() * 100

        new_volume = min(100, round(current_volume) + step)

        volume.SetMasterVolumeLevelScalar(
            new_volume / 100,
            None
        )

        return {
            "status": "success",
            "volume": new_volume
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def volume_down(step: int = 10) -> dict:
    """Decrease system volume by a percentage step."""

    try:
        if not 1 <= step <= 100:
            return {
                "status": "error",
                "message": "Step must be between 1 and 100."
            }

        volume = get_volume_interface()

        current_volume = volume.GetMasterVolumeLevelScalar() * 100

        new_volume = max(0, round(current_volume) - step)

        volume.SetMasterVolumeLevelScalar(
            new_volume / 100,
            None
        )

        return {
            "status": "success",
            "volume": new_volume
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }
