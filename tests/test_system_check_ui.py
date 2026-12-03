"""Smoke tests for fixed System-Check UI contract (no editable origin)."""

from __future__ import annotations

import json
import tkinter as tk
from unittest.mock import patch

import pytest

from kanwari_fc_helper import esi
from kanwari_fc_helper.app import (
    BLINK_INTERVAL_MS,
    BORDER_GREEN,
    BORDER_NEUTRAL,
    BORDER_RED,
    BORDER_THICK,
    KanwariFCHelperApp,
    WINDOW_GEOMETRY,
    WINDOW_MINSIZE,
)
from kanwari_fc_helper.systems import DEFAULT_TITAN_RANGE_LY, FIXED_START_SYSTEM
from kanwari_fc_helper.version import VERSION


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    try:
        root = KanwariFCHelperApp(initial_folder=None)
    except tk.TclError as exc:
        pytest.skip(f"Tk unavailable: {exc}")
    yield root
    try:
        root.destroy()
    except tk.TclError:
        pass


def test_version_and_geometry(app):
    assert VERSION == "1.0.0.4"
    assert WINDOW_GEOMETRY == "900x700"
    assert WINDOW_MINSIZE == (800, 620)
    assert app.minsize() == WINDOW_MINSIZE
    assert FIXED_START_SYSTEM == "C-J6MT"
    assert DEFAULT_TITAN_RANGE_LY == 6.0


def test_new_formup_runs_system_check_immediately(app, monkeypatch):
    """Delve911 Formup must set Ziel and call run_system_check in the same turn."""
    calls: list[str] = []

    def fake_check() -> None:
        calls.append(app.target_combo.get())

    monkeypatch.setattr(app, "run_system_check", fake_check)
    monkeypatch.setattr(
        app.pidgin_monitor, "poll_new_formups", lambda: ["1DQ1-A"]
    )

    app._poll_pidgin_formups()

    assert app.target_combo.get() == "1DQ1-A"
    assert app._last_applied_formup == "1DQ1-A"
    assert calls == ["1DQ1-A"]
    # Same Formup again must not re-fire (dedupe).
    app._poll_pidgin_formups()
    assert calls == ["1DQ1-A"]


def test_startup_leaves_target_system_empty(monkeypatch, tmp_path):
    """Saved Delve911 history must not fill System-Check when the app opens."""
    from kanwari_fc_helper.settings import set_pidgin_log_folder

    appdata = tmp_path / "appdata"
    monkeypatch.setenv("LOCALAPPDATA", str(appdata))
    folder = tmp_path / "delve"
    folder.mkdir()
    (folder / "chat.html").write_text(
        "<div>(10:00:00) bot: System: 1DQ1-A</div>\n",
        encoding="utf-8",
    )
    set_pidgin_log_folder(folder)

    try:
        started = KanwariFCHelperApp(initial_folder=None)
    except tk.TclError as exc:
        pytest.skip(f"Tk unavailable: {exc}")
    try:
        assert started.target_combo.get() == ""
        assert "Zielsystem eingeben" in started.system_check_result.cget("text")
        assert started.pidgin_formup_label.cget("text") == "Delve911 System: —"
        assert started._last_applied_formup is None
    finally:
        started.destroy()


def test_catch_up_always_fills_system_check(app, monkeypatch):
    """Newest Delve911 system must land in System-Check and be checked (no age gate)."""
    calls: list[str] = []

    def fake_check() -> None:
        calls.append(app.target_combo.get())

    monkeypatch.setattr(app, "run_system_check", fake_check)
    monkeypatch.setattr(
        app.pidgin_monitor, "peek_latest_system", lambda: "SHBF-V"
    )

    app._catch_up_pidgin_system()

    assert app.target_combo.get() == "SHBF-V"
    assert "SHBF-V" in app.pidgin_formup_label.cget("text")
    assert calls == ["SHBF-V"]

    # Label alone without combo must still be repaired.
    app.target_combo.set("")
    app._last_applied_formup = "SHBF-V"
    app._apply_formup_and_check("SHBF-V")
    assert app.target_combo.get() == "SHBF-V"
    assert calls == ["SHBF-V", "SHBF-V"]


def test_track_checkboxes_in_coverage_grid(app):
    from kanwari_fc_helper.boosts import TRACKABLE_GROUPS

    texts = []
    for child in app.winfo_children():
        _collect_label_texts(child, texts)
    assert "Track Boost Groups" not in texts
    assert any(t == "Missing Boosts / Coverage" for t in texts)
    assert set(app.group_content) == set(TRACKABLE_GROUPS)
    assert all(var.get() for var in app.group_vars.values())
    # Unchecking a group keeps the box (checkbox) but clears charge rows.
    app.group_vars["Armor"].set(False)
    app.refresh_results()
    assert "Armor" not in app.selected_groups()
    assert "Armor" in app.group_content
    assert app.group_content["Armor"].winfo_children() == []


def test_system_check_beside_boost_channels(app):
    # No origin combobox — only target entry; System-Check shares mid-row with channels.
    assert hasattr(app, "target_combo")
    assert not hasattr(app, "origin_combo")
    assert not hasattr(app, "titan_range_entry")
    texts = []
    for child in app.winfo_children():
        _collect_label_texts(child, texts)
    assert any(f"Start System: {FIXED_START_SYSTEM}" in t for t in texts)
    assert any("Boost Channels" in t for t in texts)
    assert any(t == "System-Check" for t in texts)

    channels_lf = None
    system_lf = None
    for child in app.winfo_children():
        channels_lf, system_lf = _find_mid_row_frames(child, channels_lf, system_lf)
    assert channels_lf is not None and system_lf is not None
    assert channels_lf.master is system_lf.master
    assert str(channels_lf.master.grid_slaves(row=0, column=0)[0]) == str(channels_lf)
    assert str(channels_lf.master.grid_slaves(row=0, column=1)[0]) == str(system_lf)


def test_pidgin_folder_ui_present(app):
    assert hasattr(app, "pidgin_folder_label")
    assert hasattr(app, "pidgin_formup_label")
    assert hasattr(app, "pidgin_monitor")
    texts = []
    for child in app.winfo_children():
        _collect_label_texts(child, texts)
    assert any("Delve911 System" in t for t in texts)
    assert any(t == "Kein Pidgin-Ordner gewählt" or "Pidgin" in t for t in texts)


def test_reset_stand_clears_system_and_range(app):
    app.target_combo.set("1DQ1-A")
    app.target_combo.configure(values=("1DQ1-A", "Jita"))
    app._last_applied_formup = "1DQ1-A"
    app.pidgin_monitor.last_formup = "1DQ1-A"
    app._update_pidgin_formup_label("1DQ1-A")
    app._apply_range_border(False)
    app.system_check_result.configure(text="Außerhalb der Reichweite — C-J6MT → 1DQ1-A")

    app.reset_stand()

    assert app.target_combo.get() == ""
    assert list(app.target_combo.cget("values")) == []
    assert app._last_applied_formup is None
    assert app.pidgin_monitor.last_formup is None
    assert app.pidgin_formup_label.cget("text") == "Delve911 System: —"
    assert "Zielsystem eingeben" in app.system_check_result.cget("text")
    assert app.target_border.cget("highlightbackground") == BORDER_NEUTRAL
    assert app._blink_active is False


def test_border_constants():
    assert BORDER_THICK >= 3
    assert BORDER_GREEN.startswith("#")
    assert BORDER_RED.startswith("#")
    assert 400 <= BLINK_INTERVAL_MS <= 500


def test_target_autocomplete_opens_dropdown(app, tmp_path, monkeypatch):
    """Typing 2+ chars fills Combobox values and posts the suggestion list."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    names = {f"System{i:04d}": 30_000_000 + i for i in range(120)}
    names["C-J6MT"] = 30004759
    names["1DQ1-A"] = 30004712
    names["Jita"] = 30000142
    cache_path = esi._cache_path()
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps({"names": names, "positions": {}}),
        encoding="utf-8",
    )
    app._esi_index_ready = True
    app._esi_index_loading = False
    posted: list[bool] = []
    monkeypatch.setattr(app, "_post_target_dropdown", lambda: posted.append(True))
    # Headless Tk often won't grant real focus; production still checks focus_get.
    monkeypatch.setattr(app, "focus_get", lambda: app.target_combo)

    app.target_combo.delete(0, tk.END)
    app.target_combo.insert(0, "C-J")
    with patch("kanwari_fc_helper.app.search_systems", wraps=esi.search_systems):
        app._run_target_autocomplete()

    values = list(app.target_combo.cget("values"))
    assert "C-J6MT" in values
    assert app.target_combo.get() == "C-J"
    assert posted, "Combobox dropdown must be posted after values update"


def test_autocomplete_dropdown_keeps_typing_focus(app, tmp_path, monkeypatch):
    """Popdown must not steal focus; typed text stays so the user can continue."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    names = {f"System{i:04d}": 30_000_000 + i for i in range(120)}
    names["C-J6MT"] = 30004759
    cache_path = esi._cache_path()
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps({"names": names, "positions": {}}),
        encoding="utf-8",
    )
    app._esi_index_ready = True
    app._esi_index_loading = False
    monkeypatch.setattr(app, "focus_get", lambda: app.target_combo)

    app.target_combo.delete(0, tk.END)
    app.target_combo.insert(0, "C-J")
    app.target_combo.focus_set()
    app.update()
    app._run_target_autocomplete()

    focus = str(app.tk.call("focus") or "")
    assert "popdown" not in focus
    assert app.target_combo.get() == "C-J"
    assert app._dropdown_open()
    assert app._highlighted_suggestion() == "C-J6MT"


def test_return_accepts_highlighted_suggestion(app, tmp_path, monkeypatch):
    """Enter fills the highlighted system instead of checking the raw prefix."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    names = {f"System{i:04d}": 30_000_000 + i for i in range(120)}
    names["C-J6MT"] = 30004759
    names["1DQ1-A"] = 30004712
    cache_path = esi._cache_path()
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps({"names": names, "positions": {}}),
        encoding="utf-8",
    )
    app._esi_index_ready = True
    app._esi_index_loading = False
    monkeypatch.setattr(app, "focus_get", lambda: app.target_combo)
    checked: list[str] = []
    monkeypatch.setattr(app, "run_system_check", lambda: checked.append(app.target_combo.get()))

    app.target_combo.delete(0, tk.END)
    app.target_combo.insert(0, "C-J")
    app.update()
    app._run_target_autocomplete()
    app._accept_suggestion_or_check()

    assert app.target_combo.get() == "C-J6MT"
    assert checked == ["C-J6MT"]
    assert not app._dropdown_open()


def _collect_label_texts(widget: tk.Misc, out: list[str]) -> None:
    try:
        text = widget.cget("text")
        if isinstance(text, str) and text:
            out.append(text)
    except tk.TclError:
        pass
    for child in widget.winfo_children():
        _collect_label_texts(child, out)


def _find_mid_row_frames(
    widget: tk.Misc,
    channels_lf: tk.Misc | None,
    system_lf: tk.Misc | None,
) -> tuple[tk.Misc | None, tk.Misc | None]:
    try:
        text = widget.cget("text")
    except tk.TclError:
        text = ""
    if isinstance(text, str):
        if "Boost Channels" in text:
            channels_lf = widget
        elif text == "System-Check":
            system_lf = widget
    for child in widget.winfo_children():
        channels_lf, system_lf = _find_mid_row_frames(child, channels_lf, system_lf)
    return channels_lf, system_lf
