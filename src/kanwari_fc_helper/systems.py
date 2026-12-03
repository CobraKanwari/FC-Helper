"""Solar system distance and Titan jump-range checks."""

from __future__ import annotations

import math
from dataclasses import dataclass

# CCP / community convention: SDE coordinates are meters; 1 LY ≈ this many meters.
LY_IN_METERS = 9_460_730_472_580_800.0

# Fixed FC start / Titan bridge origin (always).
FIXED_START_SYSTEM = "C-J6MT"

# Titan base 3.0 LY; Jump Drive Calibration V (skills 5) doubles → 6.0 LY.
DEFAULT_TITAN_RANGE_LY = 6.0
TITAN_SKILLS_LEVEL = 5


@dataclass(frozen=True)
class SystemPos:
    system_id: int
    name: str
    x: float
    y: float
    z: float


def distance_ly(a: SystemPos, b: SystemPos) -> float:
    """Straight-line light-year distance between two systems."""
    dx = a.x - b.x
    dy = a.y - b.y
    dz = a.z - b.z
    meters = math.sqrt(dx * dx + dy * dy + dz * dz)
    return meters / LY_IN_METERS


def in_titan_range(
    origin: SystemPos,
    target: SystemPos,
    max_ly: float = DEFAULT_TITAN_RANGE_LY,
) -> tuple[bool, float]:
    """
    Return (reachable, distance_ly).

    Reachable when distance <= max_ly (Titan jump / bridge range).
    """
    dist = distance_ly(origin, target)
    return dist <= max_ly + 1e-9, dist


def format_distance_ly_de(dist: float, *, digits: int = 2) -> str:
    """German display: comma decimal, no thousands needed for LY values."""
    raw = f"{float(dist):.{digits}f}"
    return raw.replace(".", ",")
