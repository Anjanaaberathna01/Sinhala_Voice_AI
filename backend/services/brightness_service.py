
import subprocess


def get_brightness() -> dict:
    """Get the current display brightness percentage."""

    try:
        command = (
            "Get-CimInstance -Namespace root/WMI "
            "-ClassName WmiMonitorBrightness | "
            "Select-Object -ExpandProperty CurrentBrightness"
        )

        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode != 0:
            return {
                "status": "error",
                "message": result.stderr.strip()
            }

        brightness = int(result.stdout.strip())

        return {
            "status": "success",
            "brightness": brightness
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def set_brightness(level: int) -> dict:
    """Set display brightness to a percentage."""

    try:
        if not 0 <= level <= 100:
            return {
                "status": "error",
                "message": "Brightness must be between 0 and 100."
            }

        command = (
            "$brightness = " + str(level) + "; "
            "$methods = Get-CimInstance -Namespace root/WMI "
            "-ClassName WmiMonitorBrightnessMethods; "
            "$methods | ForEach-Object { "
            "Invoke-CimMethod -InputObject $_ "
            "-MethodName WmiSetBrightness "
            "-Arguments @{Timeout=1; Brightness=$brightness} "
            "}"
        )

        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode != 0:
            return {
                "status": "error",
                "message": result.stderr.strip()
            }

        return {
            "status": "success",
            "brightness": level
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }
