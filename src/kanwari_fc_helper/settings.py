"""Persist user settings under LocalAppData."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any

from .branding import LEGACY_SETTINGS_DIR_NAME, SETTINGS_DIR_NAME
from .channels import PRESET_CHANNELS, normalize_channel_name


def _appdata_base() -> Path | None:
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    return Path(base) if base else None


def settings_dir() -> Path:
    base = _appdata_base()
    if base is None:
        return Path.home() / ".kanwari_fc_helper"
    new_dir = base / SETTINGS_DIR_NAME
    legacy_dir = base / LEGACY_SETTINGS_DIR_NAME
    if not new_dir.exists() and legacy_dir.exists():
        try:
            shutil.move(str(legacy_dir), str(new_dir))
        except OSError:
            # Fall back to reading legacy in place if move fails
            if (legacy_dir / "settings.json").is_file() and not (
                new_dir / "settings.json"
            ).is_file():
                return legacy_dir
    return new_dir


def settings_path() -> Path:
    return settings_dir() / "settings.json"


def load_settings() -> dict[str, Any]:
    path = settings_path()
    if not path.is_file():
        # One more chance: legacy path if migrate did not run
        base = _appdata_base()
        if base is not None:
            legacy = base / LEGACY_SETTINGS_DIR_NAME / "settings.json"
            if legacy.is_file():
                path = legacy
            else:
                return {}
        else:
            return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_settings(data: dict[str, Any]) -> None:
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def get_log_folder() -> Path | None:
    raw = load_settings().get("log_folder")
    if not raw:
        return None
    path = Path(str(raw))
    return path if path.is_dir() else None


def set_log_folder(folder: Path | str) -> None:
    data = load_settings()
    data["log_folder"] = str(Path(folder))
    save_settings(data)


def get_pidgin_log_folder() -> Path | None:
    raw = load_settings().get("pidgin_log_folder")
    if not raw:
        return None
    path = Path(str(raw))
    return path if path.is_dir() else None


def set_pidgin_log_folder(folder: Path | str) -> None:
    data = load_settings()
    data["pidgin_log_folder"] = str(Path(folder))
    save_settings(data)


def get_preset_channels_enabled() -> set[str]:
    data = load_settings()
    raw = data.get("preset_channels")
    if raw is None:
        return set(PRESET_CHANNELS)
    if not isinstance(raw, list):
        return set(PRESET_CHANNELS)
    allowed = {c.casefold(): c for c in PRESET_CHANNELS}
    selected: set[str] = set()
    for item in raw:
        key = normalize_channel_name(str(item)).casefold()
        if key in allowed:
            selected.add(allowed[key])
    return selected


def set_preset_channels_enabled(channels: set[str] | frozenset[str] | list[str]) -> None:
    data = load_settings()
    selected = {normalize_channel_name(str(c)).casefold() for c in channels}
    ordered = [c for c in PRESET_CHANNELS if c.casefold() in selected]
    data["preset_channels"] = ordered
    save_settings(data)


def get_custom_channels() -> list[str]:
    raw = load_settings().get("custom_channels")
    if not isinstance(raw, list):
        return []
    result: list[str] = []
    seen: set[str] = set()
    for item in raw:
        name = normalize_channel_name(str(item))
        key = name.casefold()
        if not name or key in seen:
            continue
        seen.add(key)
        result.append(name)
    return result


def set_custom_channels(channels: list[str]) -> None:
    data = load_settings()
    cleaned: list[str] = []
    seen: set[str] = set()
    for item in channels:
        name = normalize_channel_name(str(item))
        key = name.casefold()
        if not name or key in seen:
            continue
        seen.add(key)
        cleaned.append(name)
    data["custom_channels"] = cleaned
    save_settings(data)


def add_custom_channel(name: str) -> list[str]:
    channels = get_custom_channels()
    clean = normalize_channel_name(name)
    if clean and clean.casefold() not in {c.casefold() for c in channels}:
        channels.append(clean)
        set_custom_channels(channels)
    return get_custom_channels()


def remove_custom_channel(name: str) -> list[str]:
    key = normalize_channel_name(name).casefold()
    channels = [c for c in get_custom_channels() if c.casefold() != key]
    set_custom_channels(channels)
    return channels
