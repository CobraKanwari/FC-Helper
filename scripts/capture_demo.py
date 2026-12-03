"""Capture a UI screenshot under Xvfb (dev/demo only)."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kanwari_fc_helper.app import KanwariFCHelperApp  # noqa: E402


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "demo.png"
    sample = ROOT / "sample_logs"
    app = KanwariFCHelperApp(initial_folder=sample)
    app.update_idletasks()
    app.update()
    # Let the window map fully
    app.after(400, lambda: None)
    app.update()
    time.sleep(0.5)
    app.update()
    # Use scrot focused window or root
    subprocess.run(["scrot", "-u", str(out)], check=False)
    if not out.exists() or out.stat().st_size < 1000:
        subprocess.run(["scrot", str(out)], check=True)
    app.destroy()
    print(out)


if __name__ == "__main__":
    main()
