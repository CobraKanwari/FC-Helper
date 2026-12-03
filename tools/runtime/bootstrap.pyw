"""Pinned-taskbar / Start.bat entry — needs no PYTHONPATH from the parent."""

from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent  # .../Kanwari FC Helper
SRC = ROOT / "src"

sys.path.insert(0, str(SRC))
os.chdir(str(ROOT))

home_file = HERE / "python_home.txt"
if home_file.is_file():
    home = home_file.read_text(encoding="utf-8").strip()
    if home:
        os.environ["PYTHONHOME"] = home

from kanwari_fc_helper.win_taskbar import set_process_app_user_model_id

set_process_app_user_model_id()

from kanwari_fc_helper.app import main

if __name__ == "__main__":
    main()
