
import psutil


def get_ram_info() -> dict:
    """Retrieve system RAM usage and memory information."""

    try:
        memory = psutil.virtual_memory()

        total_ram = round(memory.total / (1024 ** 3), 2)
        used_ram = round(memory.used / (1024 ** 3), 2)
        available_ram = round(memory.available / (1024 ** 3), 2)
        free_ram = round(memory.free / (1024 ** 3), 2)

        return {
            "status": "success",
            "total_ram_gb": total_ram,
            "used_ram_gb": used_ram,
            "available_ram_gb": available_ram,
            "free_ram_gb": free_ram,
            "ram_usage_percent": memory.percent
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Unable to retrieve RAM information.",
            "details": str(e)
        }
