"""Build PNG + multi-size ICO from assets/kanwari-fc-helper-icon.jpg."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "assets" / "kanwari-fc-helper-icon.jpg"
RES = ROOT / "src" / "kanwari_fc_helper" / "resources"
SIZES = (16, 24, 32, 48, 64, 128, 256)


def main() -> None:
    RES.mkdir(parents=True, exist_ok=True)
    img = Image.open(SRC).convert("RGBA")
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    img = img.crop((left, top, left + side, top + side))

    png_path = RES / "app_icon.png"
    big = img.resize((256, 256), Image.Resampling.LANCZOS)
    big.save(png_path, format="PNG")
    (ROOT / "assets" / "kanwari-fc-helper-icon.png").write_bytes(png_path.read_bytes())

    # Smaller PNG for Tk iconphoto (large PNGs fail on some Windows Tk builds).
    tk_png = RES / "app_icon_64.png"
    img.resize((64, 64), Image.Resampling.LANCZOS).save(tk_png, format="PNG")

    icons = [img.resize((s, s), Image.Resampling.LANCZOS) for s in SIZES]
    ico_path = RES / "app_icon.ico"
    icons[-1].save(ico_path, format="ICO", sizes=[(s, s) for s in SIZES])
    (ROOT / "assets" / "kanwari-fc-helper-icon.ico").write_bytes(ico_path.read_bytes())
    print(f"Wrote {png_path}")
    print(f"Wrote {tk_png}")
    print(f"Wrote {ico_path}")


if __name__ == "__main__":
    main()
