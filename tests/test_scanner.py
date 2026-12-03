"""Tests for log folder scanning."""

from pathlib import Path

from kanwari_fc_helper.boosts import BoostItem
from kanwari_fc_helper.scanner import (
    capture_file_baseline,
    count_hits_in_text,
    count_term_hits,
    decode_log_bytes,
    decode_log_slice,
    dedupe_log_text,
    detect_log_encoding,
    iter_log_files,
    normalize_log_line,
    read_log_bytes,
    read_log_text,
    scan_folder,
)


def test_count_term_hits():
    text = "Armor Energizing Charge and Armor Energizing Charge again"
    assert count_term_hits(text, "Armor Energizing Charge") == 2
    assert count_term_hits(text, "Missing Charge") == 0


def test_iter_log_files(tmp_path: Path):
    (tmp_path / "a.txt").write_text("hello", encoding="utf-8")
    (tmp_path / "b.log").write_text("world", encoding="utf-8")
    (tmp_path / "c.bin").write_bytes(b"\x00")
    sub = tmp_path / "Chatlogs"
    sub.mkdir()
    (sub / "Fleet_2026.txt").write_text("fleet", encoding="utf-8")
    files = iter_log_files(tmp_path)
    names = {p.name for p in files}
    assert names == {"a.txt", "b.log", "Fleet_2026.txt"}


def test_scan_sample_logs(tmp_path: Path):
    log = tmp_path / "chat.txt"
    log.write_text(
        "\n".join(
            [
                "[ 12:00:01 ] System > Pilot joined channel",
                "[ 12:00:02 ] PilotA > Armor Energizing Charge",
                "[ 12:00:03 ] PilotB > Armor Energizing Charge",
                "[ 12:00:04 ] PilotC > Active Shielding Charge",
                "[ 12:00:05 ] PilotD > Mindlink",
            ]
        ),
        encoding="utf-8",
    )
    results = scan_folder(tmp_path, {"Armor", "Shield"})
    by_label = {row.item.label: (row.hits, row.color) for row in results}

    assert by_label["Armor Energizing Charge"] == (2, "green")
    assert by_label["Armor Reinforcement Charge"] == (0, "red")
    assert by_label["Active Shielding Charge"] == (1, "yellow")
    assert by_label["ML (Mindlink)"] == (1, "yellow")
    assert by_label["Shield Extension Charge"] == (0, "red")
    assert "Electronic Hardening Charge" not in by_label


def test_scan_missing_folder():
    results = scan_folder(None, {"Armor"})
    assert all(row.hits == 0 and row.color == "red" for row in results)


def test_count_hits_in_text_multiple_terms():
    item = BoostItem(
        group="ML",
        label="ML (Mindlink)",
        search_terms=("Mindlink", "ML-BOOST"),
    )
    text = "Mindlink and ML-BOOST and Mindlink"
    assert count_hits_in_text(text, item) == 3


def test_scan_only_selected_channels(tmp_path: Path):
    (tmp_path / "Bigboosts_20261115_120000_91593047.txt").write_text(
        "[ 12:00:01 ] Booster > Armor Energizing Charge Mindlink\n",
        encoding="utf-8",
    )
    (tmp_path / "OtherChannel_20261115_120000_91593047.txt").write_text(
        "[ 12:00:01 ] X > Armor Energizing Charge\n"
        "[ 12:00:02 ] Y > Armor Energizing Charge\n"
        "[ 12:00:03 ] Z > Armor Energizing Charge\n",
        encoding="utf-8",
    )
    results = scan_folder(tmp_path, {"Armor"}, channels={"Bigboosts"})
    by_label = {row.item.label: row.hits for row in results}
    assert by_label["Armor Energizing Charge"] == 1
    assert by_label["ML (Mindlink)"] == 1


def test_scan_empty_channels_finds_nothing(tmp_path: Path):
    (tmp_path / "Bigboosts_20261115_120000_91593047.txt").write_text(
        "[ 12:00:01 ] Booster > Armor Energizing Charge\n",
        encoding="utf-8",
    )
    results = scan_folder(tmp_path, {"Armor"}, channels=set())
    assert all(row.hits == 0 for row in results)


def test_detect_utf16_le_bom():
    bom_raw = b"\xff\xfe" + "Electronic Hardening Charge".encode("utf-16-le")
    assert detect_log_encoding(bom_raw) == "utf-16-le"
    assert "Electronic Hardening Charge" in decode_log_bytes(bom_raw)
    assert detect_log_encoding("plain utf-8".encode("utf-8")) == "utf-8"


def test_read_utf16_log_file(tmp_path: Path):
    path = tmp_path / "Kanwari-Toons_20261115_114346_91593047.txt"
    text = (
        "[ 2026.11.15 11:43:50 ] Booster > Electronic Hardening Charge "
        "Armor Energizing Charge\n"
    )
    path.write_bytes(b"\xff\xfe" + text.encode("utf-16-le"))
    loaded = read_log_text(path)
    assert "Electronic Hardening Charge" in loaded
    assert "Armor Energizing Charge" in loaded

    results = scan_folder(
        tmp_path,
        {"Armor", "Info"},
        channels={"Kanwari-Toons"},
    )
    by_label = {row.item.label: row.hits for row in results}
    assert by_label["Electronic Hardening Charge"] == 1
    assert by_label["Armor Energizing Charge"] == 1


def test_scan_utf16_bigboosts_channel(tmp_path: Path):
    path = tmp_path / "bigboosts_20260207_093409_1319140135.txt"
    body = "[ 12:00:01 ] Booster > Electronic Hardening Charge Mindlink\n"
    path.write_bytes(b"\xff\xfe" + body.encode("utf-16-le"))
    results = scan_folder(tmp_path, {"Info"}, channels={"Bigboosts"})
    by_label = {row.item.label: row.hits for row in results}
    assert by_label["Electronic Hardening Charge"] == 1
    assert by_label["ML (Mindlink)"] == 1


def test_read_log_bytes_shared_readable(tmp_path: Path):
    path = tmp_path / "shared.txt"
    raw = b"\xff\xfe" + "Electronic Hardening Charge".encode("utf-16-le")
    path.write_bytes(raw)
    assert read_log_bytes(path) == raw


def test_decode_log_slice_mid_utf16():
    full = b"\xff\xfe" + "AAA Electronic Hardening Charge".encode("utf-16-le")
    offset = 2 + len("AAA ".encode("utf-16-le"))
    delta = full[offset:]
    text = decode_log_slice(full, offset, delta)
    assert "Electronic Hardening Charge" in text
    assert "AAA" not in text


def test_normalize_log_line_strips_bom_and_whitespace():
    assert normalize_log_line("\ufeff  Armor Energizing Charge  \r") == (
        "Armor Energizing Charge"
    )


def test_dedupe_log_text_keeps_order_and_uniques():
    text = (
        "\ufeff[ 2026.11.15 12:00:00 ] Booster > Armor Energizing Charge\n"
        "[ 2026.11.15 12:00:00 ] Booster > Armor Energizing Charge\n"
        "  [ 2026.11.15 12:00:00 ] Booster > Armor Energizing Charge  \n"
        "[ 2026.11.15 12:01:00 ] Booster > Armor Energizing Charge\n"
    )
    out = dedupe_log_text(text)
    lines = out.splitlines()
    assert lines == [
        "[ 2026.11.15 12:00:00 ] Booster > Armor Energizing Charge",
        "[ 2026.11.15 12:01:00 ] Booster > Armor Energizing Charge",
    ]


def test_duplicate_charge_line_across_two_alt_logs_counts_once(tmp_path: Path):
    """Same new chat line in two CharID files (multi-alt) → hit count 1, not 2."""
    line = "[ 2026.11.15 12:05:00 ] Booster > Armor Energizing Charge\r\n"
    alt_a = tmp_path / "Kanwari-Toons_20261115_120000_11111111.txt"
    alt_b = tmp_path / "Kanwari-Toons_20261115_120000_22222222.txt"
    for path in (alt_a, alt_b):
        path.write_bytes(b"\xff\xfe" + "header\r\n".encode("utf-16-le"))

    file_baseline = capture_file_baseline(tmp_path, {"Kanwari-Toons"})
    for path in (alt_a, alt_b):
        with path.open("ab") as handle:
            handle.write(line.encode("utf-16-le"))

    results = scan_folder(
        tmp_path,
        {"Armor"},
        channels={"Kanwari-Toons"},
        file_baseline=file_baseline,
    )
    by_label = {row.item.label: (row.hits, row.color) for row in results}
    assert by_label["Armor Energizing Charge"] == (1, "yellow")
