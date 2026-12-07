
import psutil
import string


def get_disk_info() -> dict:
    """Retrieve storage information for available disk drives."""

    try:
        disk_partitions = psutil.disk_partitions(
            all=False
        )

        drives = []

        for partition in disk_partitions:
            try:
                usage = psutil.disk_usage(partition.mountpoint)

                total_gb = round(
                    usage.total / (1024 ** 3), 2
                )
                used_gb = round(
                    usage.used / (1024 ** 3), 2
                )
                free_gb = round(
                    usage.free / (1024 ** 3), 2
                )

                drives.append({
                    "drive": partition.device,
                    "mountpoint": partition.mountpoint,
                    "filesystem": partition.fstype,
                    "total_gb": total_gb,
                    "used_gb": used_gb,
                    "free_gb": free_gb,
                    "usage_percent": usage.percent
                })

            except (PermissionError, OSError):
                continue

        if not drives:
            return {
                "status": "not_available",
                "message": "No accessible disk drives found."
            }

        return {
            "status": "success",
            "total_drives": len(drives),
            "drives": drives
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Unable to retrieve disk information.",
            "details": str(e)
        }
