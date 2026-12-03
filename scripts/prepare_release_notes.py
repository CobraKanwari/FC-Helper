"""Scaffold bilingual release notes for the next version bump."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from kanwari_fc_helper.version import VERSION, bump_version

ROOT = Path(__file__).resolve().parents[1]
NOTES_DIR = ROOT / "docs" / "releases"


def render(prev: str, new: str) -> str:
    today = date.today().isoformat()
    return f"""# Kanwari FC Helper {new}

Date: {today}  
Previous version: {prev}

## English — Patch notes ({prev} → {new})

### Summary

<!-- One or two sentences describing why this release exists. -->

### Changes

- <!-- Bullet: user-visible change -->
- <!-- Bullet: fix or internal change -->

### Downloads

Download **KanwariFCHelper-v{new}-win64.zip** from the GitHub Release assets. Unzip and run `KanwariFCHelper.exe`.

---

## Deutsch — Patchnotes ({prev} → {new})

### Kurz

<!-- Ein bis zwei Sätze. -->

### Änderungen

- <!-- Aufzählung: sichtbare Änderung -->
- <!-- Aufzählung: Fix / intern -->

### Download

**KanwariFCHelper-v{new}-win64.zip** aus den GitHub-Release-Assets entpacken und `KanwariFCHelper.exe` starten.
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--from",
        dest="prev",
        default=VERSION,
        help="Previous version (default: current VERSION)",
    )
    parser.add_argument(
        "--to",
        dest="new",
        default=None,
        help="New version (default: bump of --from)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing notes file",
    )
    args = parser.parse_args()
    prev = args.prev
    new = args.new or bump_version(prev)
    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    path = NOTES_DIR / f"{new}.md"
    if path.exists() and not args.force:
        print(f"Refusing to overwrite existing {path} (use --force).")
        return 1
    path.write_text(render(prev, new), encoding="utf-8")
    print(f"Wrote {path.relative_to(ROOT)}")
    print(f"Next: edit notes, set VERSION={new} in version.py + pyproject.toml, then tag v{new}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
