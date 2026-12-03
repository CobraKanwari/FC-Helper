"""App icon resources are packaged and discoverable."""

from pathlib import Path

from kanwari_fc_helper.app import APP_USER_MODEL_ID
from kanwari_fc_helper.branding import APP_NAME, app_icon_ico, app_icon_png
from kanwari_fc_helper.win_taskbar import set_process_app_user_model_id


def test_app_name():
    assert APP_NAME == "Kanwari FC Helper"


def test_app_user_model_id():
    assert APP_USER_MODEL_ID == "Kanwari.FCHelper"
    # Must not raise on any platform (no-op off Windows).
    set_process_app_user_model_id()


def test_icon_files_exist():
    ico = app_icon_ico()
    png = app_icon_png()
    assert ico is not None and ico.is_file()
    assert png is not None and png.is_file()
    assert ico.suffix.lower() == ".ico"
    assert png.suffix.lower() == ".png"
    assert ico.stat().st_size > 100
    assert png.stat().st_size > 100
    # Absolute paths used by window-icon apply.
    assert ico.resolve().is_absolute()
    assert png.resolve().is_absolute()


def test_resources_dir_layout():
    res = Path(__file__).resolve().parents[1] / "src" / "kanwari_fc_helper" / "resources"
    assert (res / "app_icon.ico").is_file()
    assert (res / "app_icon.png").is_file()
    assert (res / "app_icon_64.png").is_file()


def test_assets_shortcut_ico():
    assets = Path(__file__).resolve().parents[1] / "assets" / "kanwari-fc-helper-icon.ico"
    assert assets.is_file()
    assert assets.stat().st_size > 100
