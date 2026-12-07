
import subprocess
import re
from pathlib import Path
from backend.services.permission_service import has_permission

PROJECT_ROOT = Path(__file__).resolve().parents[2]

LAST_WIFI_PROFILE_FILE = (
    PROJECT_ROOT / "data" / "last_wifi_profile.txt"
)


def save_connected_wifi_profile():
    """Save the currently connected Wi-Fi profile name."""

    try:
        result = subprocess.run(
            ["netsh", "wlan", "show", "interfaces"],
            capture_output=True,
            text=True,
            timeout=15
        )

        if result.returncode != 0:
            return False

        match = re.search(
            r"^\s*Profile\s*:\s*(.+?)\s*$",
            result.stdout,
            re.MULTILINE | re.IGNORECASE
        )

        if not match:
            return False

        profile_name = match.group(1).strip()

        LAST_WIFI_PROFILE_FILE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        LAST_WIFI_PROFILE_FILE.write_text(
            profile_name,
            encoding="utf-8"
        )

        return True

    except (subprocess.TimeoutExpired, OSError):
        return False

def get_wifi_adapter():
    """Automatically detect the physical Wi-Fi adapter."""

    powershell_command = (
        "Get-NetAdapter -Physical | "
        "Where-Object { "
        "$_.NdisPhysicalMedium -eq 9 -or "
        "$_.Name -match 'Wi-Fi|Wireless|WLAN' -or "
        "$_.InterfaceDescription -match 'Wi-Fi|Wireless|802.11' "
        "} | Select-Object -First 1 -ExpandProperty Name"
    )

    try:
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                powershell_command
            ],
            capture_output=True,
            text=True,
            timeout=15
        )

        if result.returncode != 0:
            return None

        adapter_name = result.stdout.strip()

        return adapter_name if adapter_name else None

    except (subprocess.TimeoutExpired, OSError):
        return None


def get_wifi_status():
    """Get the current Wi-Fi adapter status."""

    adapter_name = get_wifi_adapter()

    if not adapter_name:
        return {
            "status": "error",
            "message": "Wi-Fi adapter not found."
        }

    powershell_command = (
        f"Get-NetAdapter -Name '{adapter_name}' "
        "| Select-Object -ExpandProperty Status"
    )

    try:
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                powershell_command
            ],
            capture_output=True,
            text=True,
            timeout=15
        )

        if result.returncode != 0:
            return {
                "status": "error",
                "message": "Unable to get Wi-Fi status."
            }

        adapter_status = result.stdout.strip()

        return {
            "status": "success",
            "adapter": adapter_name,
            "wifi_status": adapter_status
        }

    except (subprocess.TimeoutExpired, OSError):
        return {
            "status": "error",
            "message": "Wi-Fi status check failed."
        }

def is_wifi_connected():
    """Check whether Wi-Fi is connected to a network."""

    try:
        result = subprocess.run(
            [
                "netsh",
                "wlan",
                "show",
                "interfaces"
            ],
            capture_output=True,
            text=True,
            timeout=15
        )

        if result.returncode != 0:
            return False

        match = re.search(
            r"^\s*State\s*:\s*(.+?)\s*$",
            result.stdout,
            re.MULTILINE | re.IGNORECASE
        )

        return bool(
            match and match.group(1).strip().lower() == "connected"
        )

    except (subprocess.TimeoutExpired, OSError):
        return False


def get_wifi_connection_status():
    """Get Wi-Fi connection state and connected profile."""

    try:
        result = subprocess.run(
            ["netsh", "wlan", "show", "interfaces"],
            capture_output=True,
            text=True,
            timeout=15
        )

        if result.returncode != 0:
            return {
                "status": "error",
                "message": "Unable to get Wi-Fi connection details."
            }

        output = result.stdout

        state_match = re.search(
            r"^\s*State\s*:\s*(.+?)\s*$",
            output,
            re.MULTILINE | re.IGNORECASE
        )

        profile_match = re.search(
            r"^\s*Profile\s*:\s*(.+?)\s*$",
            output,
            re.MULTILINE | re.IGNORECASE
        )

        state = (
            state_match.group(1).strip()
            if state_match else "disconnected"
        )

        connected = state.lower() == "connected"

        return {
            "status": "success",
            "connected": connected,
            "connection_state": state,
            "profile": (
                profile_match.group(1).strip()
                if connected and profile_match
                else None
            )
        }

    except (subprocess.TimeoutExpired, OSError) as e:
        return {
            "status": "error",
            "message": "Wi-Fi connection status check failed.",
            "details": str(e)
        }

def turn_wifi_on():
    """Reconnect to the previously connected Wi-Fi profile."""

    if not has_permission("wifi_control"):
        return {
            "status": "permission_required",
            "message": "Wi-Fi control permission has not been granted."
        }

    adapter_name = get_wifi_adapter()

    if not adapter_name:
        return {
            "status": "error",
            "message": "Wi-Fi adapter not found."
        }

    if not LAST_WIFI_PROFILE_FILE.exists():
        return {
            "status": "error",
            "message": "No saved Wi-Fi profile found."
        }

    profile_name = LAST_WIFI_PROFILE_FILE.read_text(
        encoding="utf-8"
    ).strip()

    if not profile_name:
        return {
            "status": "error",
            "message": "Saved Wi-Fi profile is empty."
        }

    try:
        result = subprocess.run(
            [
                "netsh",
                "wlan",
                "connect",
                f"name={profile_name}",
                f"interface={adapter_name}"
            ],
            capture_output=True,
            text=True,
            timeout=20
        )

        if result.returncode != 0:
            return {
                "status": "error",
                "message": result.stderr.strip()
                or result.stdout.strip()
                or "Unable to connect to saved Wi-Fi profile."
            }

        # Verify the actual Wi-Fi connection.
        if is_wifi_connected():
            return {
                "status": "success",
                "message": "Connected to Wi-Fi successfully.",
                "profile": profile_name,
                "adapter": adapter_name
            }

        return {
            "status": "connecting",
            "message": "Wi-Fi connection request sent. Connection is not confirmed yet.",
            "profile": profile_name,
            "adapter": adapter_name
        }

    except (subprocess.TimeoutExpired, OSError) as e:
        return {
            "status": "error",
            "message": "Wi-Fi connection failed.",
            "details": str(e)
        }


def turn_wifi_off():
    """Disconnect from the current Wi-Fi network."""

    if not has_permission("wifi_control"):
        return {
            "status": "permission_required",
            "message": "Wi-Fi control permission has not been granted."
        }

    adapter_name = get_wifi_adapter()

    if not adapter_name:
        return {
            "status": "error",
            "message": "Wi-Fi adapter not found."
        }

    # Save the currently connected Wi-Fi profile.
    save_connected_wifi_profile()

    try:
        result = subprocess.run(
            [
                "netsh",
                "wlan",
                "disconnect",
                f"interface={adapter_name}"
            ],
            capture_output=True,
            text=True,
            timeout=15
        )

        if result.returncode != 0:
            return {
                "status": "error",
                "message": result.stderr.strip()
                or "Unable to disconnect from Wi-Fi."
            }

        return {
            "status": "success",
            "message": "Disconnected from Wi-Fi successfully.",
            "adapter": adapter_name
        }

    except (subprocess.TimeoutExpired, OSError) as e:
        return {
            "status": "error",
            "message": "Wi-Fi disconnection failed.",
            "details": str(e)
        }
