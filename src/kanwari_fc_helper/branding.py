"""User-facing product name and settings folder (no hyphen)."""

from __future__ import annotations

from pathlib import Path

APP_NAME = "Kanwari FC Helper"
SETTINGS_DIR_NAME = "Kanwari FC Helper"
# Legacy AppData folder from versions that used a hyphen.
LEGACY_SETTINGS_DIR_NAME = "Kanwari-FC-Helper"

_RESOURCES = Path(__file__).resolve().parent / "resources"


def app_icon_ico() -> Path | None:
    """Windows .ico for window / shortcut (packaged under resources/)."""
    path = _RESOURCES / "app_icon.ico"
    return path if path.is_file() else None


def app_icon_png() -> Path | None:
    """PNG for Tk iconphoto (prefer 64px; fall back to full PNG)."""
    for name in ("app_icon_64.png", "app_icon.png"):
        path = _RESOURCES / name
        if path.is_file():
            return path
    return None
