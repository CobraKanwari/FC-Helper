"""Boost chat channels to scan in EVE log files."""

from __future__ import annotations

import re
from pathlib import Path

# Preset channels from FC boost dropdown (without "-- None --" / "[In use]").
PRESET_CHANNELS: tuple[str, ...] = (
    "Awesomeboosts",
    "Bestboosts",
    "Bigboosts",
    "Destroyerboosts",
    "Incredibleboosts",
    "Littleboosts",
)

# EVE chat logs: ChannelName_YYYYMMDD_HHMMSS.txt
# or ChannelName_YYYYMMDD_HHMMSS_CHARACTERID.txt (current client naming).
_LOG_NAME_RE = re.compile(
    r"^(.+)_(\d{8})_(\d{6})(?:_(\d+))?$",
    re.IGNORECASE,
)


def normalize_channel_name(name: str) -> str:
    """Strip UI suffixes like [In use] and surrounding whitespace."""
    text = name.strip()
    text = re.sub(r"\s*\[.*?\]\s*", "", text).strip()
    return text


def channel_name_from_log_path(path: Path) -> str:
    """Extract channel name from an EVE chat log filename."""
    stem = path.stem
    match = _LOG_NAME_RE.match(stem)
    if match:
        return match.group(1)
    return stem


def channel_matches(log_channel: str, wanted: str) -> bool:
    """Case-insensitive equality after normalization."""
    return normalize_channel_name(log_channel).casefold() == normalize_channel_name(
        wanted
    ).casefold()


def is_log_for_channels(path: Path, channels: set[str] | frozenset[str]) -> bool:
    """True if this log file belongs to one of the selected channel names."""
    if not channels:
        return False
    log_channel = channel_name_from_log_path(path)
    return any(channel_matches(log_channel, wanted) for wanted in channels)


def merge_channels(
    preset_selected: set[str] | frozenset[str],
    custom_channels: list[str] | tuple[str, ...],
) -> set[str]:
    """Union of checked presets and custom channel names (normalized, case-unique)."""
    by_key: dict[str, str] = {}
    for name in list(preset_selected) + list(custom_channels):
        clean = normalize_channel_name(name)
        if not clean:
            continue
        key = clean.casefold()
        if key not in by_key:
            by_key[key] = clean
    return set(by_key.values())
