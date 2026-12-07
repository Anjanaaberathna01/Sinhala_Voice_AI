
import subprocess

from backend.services.permission_service import has_permission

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


def turn_wifi_on():
    """Turn Wi-Fi on after checking saved permission."""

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

    powershell_command = (
        "Get-NetAdapter -Physical | "
        "Where-Object { $_.Name -eq "
        f"'{adapter_name}' "
        "} | Enable-NetAdapter -Confirm:$false"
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
            timeout=30
        )

        if result.returncode != 0:
            return {
                "status": "error",
                "message": result.stderr.strip() or
                           "Unable to turn Wi-Fi on."
            }

        return {
            "status": "success",
            "message": "Wi-Fi turned on successfully."
        }

    except (subprocess.TimeoutExpired, OSError):
        return {
            "status": "error",
            "message": "Wi-Fi activation failed."
        }


def turn_wifi_off():
    """Turn Wi-Fi off after checking saved permission."""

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

    powershell_command = (
        "Get-NetAdapter -Physical | "
        "Where-Object { $_.Name -eq "
        f"'{adapter_name}' "
        "} | Disable-NetAdapter -Confirm:$false"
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
            timeout=30
        )

        if result.returncode != 0:
            return {
                "status": "error",
                "message": result.stderr.strip() or
                           "Unable to turn Wi-Fi off."
            }

        return {
            "status": "success",
            "message": "Wi-Fi turned off successfully."
        }

    except (subprocess.TimeoutExpired, OSError):
        return {
            "status": "error",
            "message": "Wi-Fi deactivation failed."
        }
