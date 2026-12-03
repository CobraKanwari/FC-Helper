"""Windows taskbar identity (no external helper EXE — NAS-safe)."""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path

APP_USER_MODEL_ID = "Kanwari.FCHelper"


def set_process_app_user_model_id(app_id: str = APP_USER_MODEL_ID) -> None:
    """Must run before any Tk window is created."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(str(app_id))
    except (AttributeError, OSError, ValueError):
        pass


def project_root() -> Path:
    """Kanwari FC Helper project root (parent of src/)."""
    return Path(__file__).resolve().parents[2]


def runtime_dir() -> Path:
    return project_root() / "tools" / "runtime"


def launcher_exe() -> Path:
    return runtime_dir() / "KanwariFCHelper.exe"


def bootstrap_pyw() -> Path:
    return runtime_dir() / "bootstrap.pyw"


def relaunch_command_line() -> str:
    """Documented relaunch line for shortcuts / pinning the .lnk."""
    exe = launcher_exe()
    boot = bootstrap_pyw()
    return f'"{exe}" "{boot}"'
