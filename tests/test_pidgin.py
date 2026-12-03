"""Unit tests for Pidgin HTML clean / Delve911 System field extraction."""

from __future__ import annotations

import os
from pathlib import Path

from kanwari_fc_helper.pidgin import (
    DELVE911_FOLDER_NAME,
    PidginSessionMonitor,
    clean_html,
    extract_formup_system,
    latest_html_log_files,
    normalize_pidgin_text,
    parse_chat_line,
    resolve_delve911_folder,
)


def test_clean_html_strips_tags_and_entities():
    raw = "<div>(12:00:01) Alice: ping &amp; go</div><br/>"
    assert clean_html(raw) == "(12:00:01) Alice: ping & go"


def test_parse_chat_line_extracts_sender_and_body():
    sender, body = parse_chat_line("(12:00:01) cobra_kanwari: !bping all now")
    assert sender == "cobra_kanwari"
    assert body == "!bping all now"


def test_normalize_pidgin_text_strips_zero_width():
    raw = "System:\u200d\ufeff SHBF-V"
    assert normalize_pidgin_text(raw) == "System: SHBF-V"


def test_extract_ignores_formup_location():
    """Delve911: Formup is always C-J — never use it as Titan-check target."""
    body = (
        "Blue Cap\n"
        "FC Name:\u200d\ufeff Cobra Kanwari\n"
        "Formup Location: C-J6MT"
    )
    assert extract_formup_system(body) is None
    assert extract_formup_system("Form-up Location: Jita") is None
    assert extract_formup_system("Formup System: GE-8JV") is None


def test_extract_delve911_system_field():
    """Live Delve911 !bping uses only 'System:'."""
    assert extract_formup_system("System: SHBF-V") == "SHBF-V"
    assert extract_formup_system("System : F3-8X2") == "F3-8X2"
    assert extract_formup_system("no system field here") is None
    raw = (
        '<span style="color: #A82F2F">'
        '<span style="font-size: smaller">(20:11:30)</span> '
        "<b>skorhard:</b></span> !bping all Rorqual Tackled <br/>"
        "Rorqual Name: Skorhard<br/>"
        "System: SHBF-V<br/>"
        "Location In System (Anomaly or Moon): RHJ-188<br/>"
        "Name of Cyno (On perch, 300km away):Lemmec<br>"
    )
    assert extract_formup_system(raw) == "SHBF-V"


def test_extract_ignores_location_in_system_template():
    # Broken / incomplete template must not yield "Location" as a system.
    assert (
        extract_formup_system(
            "System: Location In System (Anomaly or Moon):  27-HP0 smooth glacial mass"
        )
        is None
    )


def test_latest_html_log_files_picks_newest(tmp_path: Path):
    folder = tmp_path / "chat"
    folder.mkdir()
    old = folder / "old.html"
    new = folder / "new.html"
    old.write_text("old", encoding="utf-8")
    new.write_text("new", encoding="utf-8")
    os.utime(old, (1, 1))
    os.utime(new, (100, 100))
    latest = latest_html_log_files([folder])
    assert latest == [new]


def test_latest_html_log_files_ignores_missing_dirs(tmp_path: Path):
    assert latest_html_log_files([tmp_path / "missing"]) == []


def test_resolve_delve911_under_jabber_parent(tmp_path: Path):
    account = tmp_path / "cobra_kanwari@goonfleet.com"
    delve = account / DELVE911_FOLDER_NAME
    delve.mkdir(parents=True)
    (delve / "2026-01-01.123456.html").write_text("x", encoding="utf-8")
    assert resolve_delve911_folder(tmp_path) == delve
    assert resolve_delve911_folder(account) == delve
    assert resolve_delve911_folder(delve) == delve


def test_session_monitor_only_new_systems(tmp_path: Path):
    folder = tmp_path / DELVE911_FOLDER_NAME
    folder.mkdir()
    log = folder / "chat.html"
    log.write_text(
        "<div>(10:00:00) bot: System: C-J6MT</div>\n",
        encoding="utf-8",
    )
    mon = PidginSessionMonitor()
    mon.set_folder(folder)
    assert mon.poll_new_formups() == []  # baseline
    assert mon.last_formup is None

    with log.open("a", encoding="utf-8") as fh:
        fh.write("<div>(10:01:00) bot: System: 1DQ1-A</div>\n")
    assert mon.poll_new_formups() == ["1DQ1-A"]
    assert mon.last_formup == "1DQ1-A"
    assert mon.poll_new_formups() == []


def test_session_monitor_ignores_formup_only_lines(tmp_path: Path):
    folder = tmp_path / DELVE911_FOLDER_NAME
    folder.mkdir()
    log = folder / "chat.html"
    log.write_text("<div>(10:00:00) x: hello</div>\n", encoding="utf-8")
    mon = PidginSessionMonitor()
    mon.set_folder(folder)
    assert mon.poll_new_formups() == []
    with log.open("a", encoding="utf-8") as fh:
        fh.write("<div>(10:01:00) bot: Formup Location: C-J6MT</div>\n")
    assert mon.poll_new_formups() == []


def test_session_monitor_picks_system_field_pings(tmp_path: Path):
    folder = tmp_path / DELVE911_FOLDER_NAME
    folder.mkdir()
    log = folder / "chat.html"
    log.write_text("<div>(10:00:00) x: hello</div>\n", encoding="utf-8")
    mon = PidginSessionMonitor()
    mon.set_folder(folder)
    assert mon.poll_new_formups() == []
    with log.open("a", encoding="utf-8") as fh:
        fh.write(
            "<div>(20:11:30) skorhard: !bping all<br/>System: SHBF-V<br/></div>\n"
        )
    assert mon.poll_new_formups() == ["SHBF-V"]
    assert mon.peek_latest_system() == "SHBF-V"
