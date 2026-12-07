
import platform
import psutil
import winreg


def get_cpu_name() -> str:
    """Get the CPU model name from Windows registry."""
    try:
        registry_path = (
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        )

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            registry_path
        ) as key:
            cpu_name, _ = winreg.QueryValueEx(
                key, "ProcessorNameString"
            )

        return cpu_name.strip()

    except (OSError, ImportError):
        return platform.processor() or "Unknown CPU"


def get_cpu_info() -> dict:
    """Retrieve CPU usage, cores and frequency."""

    try:
        # Measure CPU usage over a one-second interval
        cpu_usage = psutil.cpu_percent(interval=1)

        # Get physical and logical core counts
        physical_cores = psutil.cpu_count(logical=False)
        logical_cores = psutil.cpu_count(logical=True)

        # Get CPU frequency information
        frequency = psutil.cpu_freq()

        if frequency:
            current_frequency = round(frequency.current, 2)
            max_frequency = round(frequency.max, 2)
            min_frequency = round(frequency.min, 2)
        else:
            current_frequency = None
            max_frequency = None
            min_frequency = None

        return {
            "status": "success",
            "cpu_name": get_cpu_name(),
            "cpu_usage_percent": cpu_usage,
            "physical_cores": physical_cores,
            "logical_cores": logical_cores,
            "frequency_mhz": current_frequency,
            "max_frequency_mhz": max_frequency,
            "min_frequency_mhz": min_frequency
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Unable to retrieve CPU information.",
            "details": str(e)
        }
