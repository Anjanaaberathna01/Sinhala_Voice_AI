
import platform
import socket
import psutil
import subprocess
import winreg
from datetime import timedelta


def get_windows_info() -> dict:
    """Get Windows version and build information."""

    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
        ) as key:

            product_name, _ = winreg.QueryValueEx(
                key, "ProductName"
            )

            display_version = winreg.QueryValueEx(
                key, "DisplayVersion"
            )[0] if _value_exists(key, "DisplayVersion") else "Unknown"

            build_number = winreg.QueryValueEx(
                key, "CurrentBuild"
            )[0]

        return {
            "windows_name": product_name,
            "display_version": display_version,
            "build_number": build_number
        }

    except Exception:
        return {
            "windows_name": platform.system(),
            "display_version": platform.version(),
            "build_number": "Unknown"
        }


def _value_exists(key, value_name: str) -> bool:
    """Check whether a Windows registry value exists."""

    try:
        winreg.QueryValueEx(key, value_name)
        return True
    except OSError:
        return False


def get_system_model() -> dict:
    """Get system manufacturer and model."""

    try:
        command = (
            "Get-CimInstance Win32_ComputerSystem | "
            "Select-Object Manufacturer, Model | "
            "ConvertTo-Json -Compress"
        )

        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            timeout=15
        )

        if result.returncode == 0 and result.stdout.strip():
            import json
            data = json.loads(result.stdout)

            return {
                "manufacturer": data.get("Manufacturer"),
                "model": data.get("Model")
            }

    except Exception:
        pass

    return {
        "manufacturer": "Unknown",
        "model": "Unknown"
    }


def get_system_info() -> dict:
    """Retrieve general computer and operating system information."""

    try:
        boot_time = psutil.boot_time()
        uptime_seconds = int(psutil.time.time() - boot_time)

        uptime = str(timedelta(seconds=uptime_seconds))

        windows_info = get_windows_info()
        system_model = get_system_model()

        return {
            "status": "success",
            "computer_name": socket.gethostname(),
            "operating_system": platform.system(),
            "windows_info": windows_info,
            "system_manufacturer": system_model["manufacturer"],
            "system_model": system_model["model"],
            "processor_architecture": platform.machine(),
            "python_version": platform.python_version(),
            "system_uptime": uptime
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Unable to retrieve system information.",
            "details": str(e)
        }
