"""Capture the Tk UI on Windows into a PNG (verification helper)."""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kanwari_fc_helper.app import KanwariFCHelperApp  # noqa: E402


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "demo.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sample = ROOT / "sample_logs"

    # Pillow is only needed for this one-shot capture helper
    import subprocess

    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q", "pillow"],
        check=True,
    )
    from PIL import ImageGrab  # noqa: E402

    app = KanwariFCHelperApp(initial_folder=sample if sample.is_dir() else None)
    app.update_idletasks()
    app.update()
    app.deiconify()
    app.lift()
    app.attributes("-topmost", True)
    app.update()
    time.sleep(0.8)
    app.update_idletasks()
    app.update()

    x = app.winfo_rootx()
    y = app.winfo_rooty()
    w = app.winfo_width()
    h = app.winfo_height()
    img = ImageGrab.grab(bbox=(x, y, x + w, y + h))
    img.save(out)
    app.destroy()
    print(out)
    if not out.exists() or out.stat().st_size < 200:
        raise SystemExit(f"Screenshot missing or too small: {out}")


if __name__ == "__main__":
    main()
