"""Application version string and bump helpers."""

from __future__ import annotations

VERSION = "1.0.0.4"


def parse_version(version: str) -> list[int]:
    parts = version.strip().split(".")
    if len(parts) != 4:
        raise ValueError(f"Version must have 4 parts, got: {version!r}")
    nums = [int(p) for p in parts]
    for n in nums:
        if n < 0 or n > 9:
            raise ValueError(f"Each version digit must be 0–9, got: {version!r}")
    return nums


def format_version(parts: list[int]) -> str:
    if len(parts) != 4:
        raise ValueError("Version must have exactly 4 parts")
    for n in parts:
        if n < 0 or n > 9:
            raise ValueError("Each version digit must be 0–9")
    return ".".join(str(n) for n in parts)


def bump_version(version: str = VERSION) -> str:
    """Bump last digit 0–9 with carry to the left (e.g. 1.0.0.9 → 1.0.1.0)."""
    parts = parse_version(version)
    for i in range(3, -1, -1):
        if parts[i] < 9:
            parts[i] += 1
            return format_version(parts)
        parts[i] = 0
    # Overflow from major: wrap major back to 1.0.0.0 style start is unusual;
    # keep carry into a 5th conceptual digit by capping major at 9 → 0 and raise.
    raise ValueError(f"Version overflow beyond 9.9.9.9 from {version!r}")
