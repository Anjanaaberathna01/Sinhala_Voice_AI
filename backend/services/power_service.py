
import subprocess


def _run_windows_command(command: list[str]) -> dict:
    """Run a Windows system command safely."""

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )

        if result.returncode != 0:
            return {
                "status": "error",
                "message": "Windows command failed.",
                "details": result.stderr.strip()
            }

        return {
            "status": "success",
            "message": "Windows command executed successfully."
        }

    except subprocess.TimeoutExpired:
        return {
            "status": "error",
            "message": "Windows command timed out."
        }

    except OSError as e:
        return {
            "status": "error",
            "message": str(e)
        }


def shutdown_pc() -> dict:
    """Shut down Windows."""

    return _run_windows_command([
        "shutdown", "/s", "/t", "0"
    ])


def restart_pc() -> dict:
    """Restart Windows."""

    return _run_windows_command([
        "shutdown", "/r", "/t", "0"
    ])


def sleep_pc() -> dict:
    """Put Windows into sleep mode."""

    return _run_windows_command([
        "rundll32.exe",
        "powrprof.dll,SetSuspendState",
        "0,1,0"
    ])


def hibernate_pc() -> dict:
    """Hibernate Windows."""

    return _run_windows_command([
        "shutdown", "/h"
    ])


def lock_pc() -> dict:
    """Lock the Windows workstation."""

    return _run_windows_command([
        "rundll32.exe",
        "user32.dll,LockWorkStation"
    ])


def sign_out_pc() -> dict:
    """Sign out the current Windows user."""

    return _run_windows_command([
        "shutdown", "/l"
    ])
