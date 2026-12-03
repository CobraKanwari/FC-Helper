"""Scaffold bilingual release notes for docs/releases/<version>.md."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASES_DIR = ROOT / "docs" / "releases"


def template(version: str, previous: str) -> str:
    today = date.today().isoformat()
    return f"""# Kanwari FC Helper {version}

Date: {today}  
Previous version: {previous}

## English — Patch notes ({previous} → {version})

### Summary

- TODO: one-line summary of this release.

### Changes

- TODO: list user-visible changes.

### Downloads

Windows portable build: GitHub Release **v{version}** → asset `KanwariFCHelper-v{version}-win64.zip`.

---

## Deutsch — Patchnotes ({previous} → {version})

### Kurz

- TODO: eine Zeile Zusammenfassung.

### Änderungen

- TODO: sichtbare Änderungen auflisten.

### Download

Windows-Build: GitHub Release **v{version}** → `KanwariFCHelper-v{version}-win64.zip`.
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Create release notes stub.")
    parser.add_argument("version", help="New version, e.g. 1.0.0.5")
    parser.add_argument(
        "--previous",
        required=True,
        help="Previous version, e.g. 1.0.0.4",
    )
    parser.add_argument("--force", action="store_true", help="Overwrite existing file")
    args = parser.parse_args()

    RELEASES_DIR.mkdir(parents=True, exist_ok=True)
    path = RELEASES_DIR / f"{args.version}.md"
    if path.exists() and not args.force:
        print(f"Already exists: {path}")
        return 0
    path.write_text(template(args.version, args.previous), encoding="utf-8")
    print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())