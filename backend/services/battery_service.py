
import subprocess
import json


def get_battery_info() -> dict:
    """Get battery percentage and charging status."""

    powershell_command = (
        "Get-CimInstance Win32_Battery | "
        "Select-Object EstimatedChargeRemaining, "
        "BatteryStatus | ConvertTo-Json -Compress"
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
                "message": "Unable to retrieve battery information.",
                "details": result.stderr.strip()
            }

        if not result.stdout.strip():
            return {
                "status": "not_available",
                "message": "No battery detected on this device."
            }

        battery_data = json.loads(result.stdout)

        if isinstance(battery_data, list):
            battery_data = battery_data[0]

        battery_status = battery_data.get("BatteryStatus")

        charging = battery_status in {2, 6, 7, 8, 9}

        return {
            "status": "success",
            "battery_percentage": battery_data.get(
                "EstimatedChargeRemaining"
            ),
            "charging": charging,
            "battery_status_code": battery_status
        }

    except (subprocess.TimeoutExpired, OSError, json.JSONDecodeError) as e:
        return {
            "status": "error",
            "message": "Battery information check failed.",
            "details": str(e)
        }
