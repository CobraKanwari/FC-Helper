"""Taskbar relaunch helpers (no GUI required)."""

from pathlib import Path

from kanwari_fc_helper.win_taskbar import (
    APP_USER_MODEL_ID,
    bootstrap_pyw,
    launcher_exe,
    project_root,
    relaunch_command_line,
    runtime_dir,
)


def test_app_user_model_id():
    assert APP_USER_MODEL_ID == "Kanwari.FCHelper"


def test_paths_point_at_project():
    root = project_root()
    assert (root / "src" / "kanwari_fc_helper").is_dir()
    assert runtime_dir() == root / "tools" / "runtime"


def test_relaunch_command_mentions_bootstrap():
    cmd = relaunch_command_line()
    # May still mention bootstrap for docs; launcher is zero-arg C# now.
    assert "KanwariFCHelper.exe" in cmd or "bootstrap.pyw" in cmd
    assert '"' in cmd


def test_bootstrap_file_if_present():
    boot = bootstrap_pyw()
    if boot.is_file():
        text = boot.read_text(encoding="utf-8")
        assert "kanwari_fc_helper" in text
        assert "sys.path" in text


def test_no_runtime_shellprops_dependency():
    # SetShellProps.exe must not be required at app runtime (NAS / 0xc0000142).
    import kanwari_fc_helper.win_taskbar as wt

    assert not hasattr(wt, "apply_pin_relaunch_to_window")
    assert not hasattr(wt, "set_shell_props_exe")
