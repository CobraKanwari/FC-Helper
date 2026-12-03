"""Tests for session file-offset baseline / delta counting."""

from pathlib import Path

from kanwari_fc_helper.boosts import BoostItem, status_color
from kanwari_fc_helper.scanner import (
    apply_baseline,
    capture_baseline,
    capture_file_baseline,
    merge_baseline,
    merge_file_baseline,
    scan_folder,
)


def _row(label: str, hits: int, group: str = "Armor") -> tuple[BoostItem, int, str]:
    item = BoostItem(group=group, label=label, search_terms=(label,))
    return item, hits, status_color(hits)


def _write_utf16(path: Path, text: str) -> None:
    path.write_bytes(b"\xff\xfe" + text.encode("utf-16-le"))


def _append_utf16(path: Path, text: str) -> None:
    """Append UTF-16 LE text without rewriting the BOM (EVE-style growth)."""
    with path.open("ab") as handle:
        handle.write(text.encode("utf-16-le"))


def test_capture_and_apply_baseline_zeros_out():
    raw = [
        _row("Armor Energizing Charge", 38),
        _row("ML (Mindlink)", 3, group="ML"),
    ]
    baseline = capture_baseline(raw)
    assert baseline["Armor Energizing Charge"] == 38
    assert baseline["ML (Mindlink)"] == 3

    deltas = apply_baseline(raw, baseline)
    by_label = {row.item.label: (row.hits, row.color) for row in deltas}
    assert by_label["Armor Energizing Charge"] == (0, "red")
    assert by_label["ML (Mindlink)"] == (0, "red")


def test_apply_baseline_counts_only_new_hits():
    raw_start = [_row("Armor Energizing Charge", 10)]
    baseline = capture_baseline(raw_start)

    raw_later = [_row("Armor Energizing Charge", 12)]
    deltas = apply_baseline(raw_later, baseline)
    assert deltas[0].hits == 2
    assert deltas[0].color == "green"


def test_apply_baseline_never_negative():
    raw = [_row("Armor Energizing Charge", 5)]
    baseline = {"Armor Energizing Charge": 9}
    deltas = apply_baseline(raw, baseline)
    assert deltas[0].hits == 0
    assert deltas[0].color == "red"


def test_reset_retakes_baseline():
    """Reset = capture_baseline(current); then deltas are 0 until new hits."""
    first = [_row("Shield Extension Charge", 15, group="Shield")]
    baseline = capture_baseline(first)
    assert apply_baseline(first, baseline)[0].hits == 0

    grown = [_row("Shield Extension Charge", 18, group="Shield")]
    assert apply_baseline(grown, baseline)[0].hits == 3

    # Stand zurücksetzen
    baseline = capture_baseline(grown)
    assert apply_baseline(grown, baseline)[0].hits == 0
    assert apply_baseline(grown, baseline)[0].color == "red"


def test_merge_baseline_anchors_new_labels():
    baseline = {"Armor Energizing Charge": 10}
    results = [
        _row("Armor Energizing Charge", 12),
        _row("Rapid Repair Charge", 7),
    ]
    merged = merge_baseline(baseline, results)
    assert merged["Armor Energizing Charge"] == 10  # unchanged
    assert merged["Rapid Repair Charge"] == 7  # anchored at current

    deltas = apply_baseline(results, merged)
    by_label = {row.item.label: row.hits for row in deltas}
    assert by_label["Armor Energizing Charge"] == 2
    assert by_label["Rapid Repair Charge"] == 0



def test_scan_then_baseline_ignores_history(tmp_path: Path):
    # Unique chat lines (timestamp+speaker); identical bare strings would be
    # collapsed by cross-file line dedupe used for multi-alt logs.
    log = tmp_path / "Bigboosts_20261115_120000_91593047.txt"
    log.write_text(
        "\n".join(
            [
                "[ 12:00:01 ] A > Armor Energizing Charge",
                "[ 12:00:02 ] B > Armor Energizing Charge",
                "[ 12:00:03 ] C > Armor Energizing Charge",
                "[ 12:00:04 ] D > Mindlink",
            ]
        ),
        encoding="utf-8",
    )
    raw = scan_folder(tmp_path, {"Armor"}, channels={"Bigboosts"})
    baseline = capture_baseline(raw)
    deltas = apply_baseline(raw, baseline)
    assert all(row.hits == 0 and row.color == "red" for row in deltas)

    log.write_text(
        log.read_text(encoding="utf-8")
        + "\n[ 12:00:05 ] E > Armor Energizing Charge\n",
        encoding="utf-8",
    )
    raw2 = scan_folder(tmp_path, {"Armor"}, channels={"Bigboosts"})
    deltas2 = apply_baseline(raw2, baseline)
    by_label = {row.item.label: row.hits for row in deltas2}
    assert by_label["Armor Energizing Charge"] == 1
    assert by_label["ML (Mindlink)"] == 0


def test_file_baseline_zeros_existing_utf16(tmp_path: Path):
    log = tmp_path / "Kanwari-Toons_20261115_120000_91593047.txt"
    _write_utf16(
        log,
        "[ 2026.11.15 12:00:00 ] Booster > Electronic Hardening Charge "
        "Armor Energizing Charge\r\n",
    )
    file_baseline = capture_file_baseline(tmp_path, {"Kanwari-Toons"})
    assert len(file_baseline) == 1
    assert next(iter(file_baseline.values())) == log.stat().st_size

    results = scan_folder(
        tmp_path,
        {"Armor", "Info"},
        channels={"Kanwari-Toons"},
        file_baseline=file_baseline,
    )
    assert all(row.hits == 0 and row.color == "red" for row in results)


def test_file_baseline_append_utf16_delta_one(tmp_path: Path):
    """Append charge to UTF-16 log after baseline → displayed delta 1."""
    log = tmp_path / "Kanwari-Toons_20261115_120000_91593047.txt"
    _write_utf16(
        log,
        "[ 2026.11.15 12:00:00 ] Booster > Electronic Hardening Charge\r\n",
    )
    file_baseline = capture_file_baseline(tmp_path, {"Kanwari-Toons"})

    _append_utf16(
        log,
        "[ 2026.11.15 12:01:00 ] OtherPilot > Electronic Hardening Charge\r\n",
    )
    results = scan_folder(
        tmp_path,
        {"Info"},
        channels={"Kanwari-Toons"},
        file_baseline=file_baseline,
    )
    by_label = {row.item.label: (row.hits, row.color) for row in results}
    assert by_label["Electronic Hardening Charge"] == (1, "yellow")
    assert by_label["ML (Mindlink)"] == (0, "red")


def test_file_baseline_reset_then_zero(tmp_path: Path):
    """After append+delta, reset baseline → counts back to 0."""
    log = tmp_path / "Kanwari-Toons_20261115_120000_91593047.txt"
    _write_utf16(log, "[ 12:00:00 ] A > Electronic Hardening Charge\r\n")
    file_baseline = capture_file_baseline(tmp_path, {"Kanwari-Toons"})
    _append_utf16(log, "[ 12:01:00 ] B > Electronic Hardening Charge\r\n")

    mid = scan_folder(
        tmp_path,
        {"Info"},
        channels={"Kanwari-Toons"},
        file_baseline=file_baseline,
    )
    assert {row.item.label: row.hits for row in mid}["Electronic Hardening Charge"] == 1

    # Stand zurücksetzen
    file_baseline = capture_file_baseline(tmp_path, {"Kanwari-Toons"})
    after_reset = scan_folder(
        tmp_path,
        {"Info"},
        channels={"Kanwari-Toons"},
        file_baseline=file_baseline,
    )
    assert all(row.hits == 0 and row.color == "red" for row in after_reset)


def test_brand_new_file_counts_full_content(tmp_path: Path):
    existing = tmp_path / "Kanwari-Toons_20261115_120000_91593047.txt"
    _write_utf16(existing, "[ 12:00:00 ] Old > Electronic Hardening Charge\r\n")
    file_baseline = capture_file_baseline(tmp_path, {"Kanwari-Toons"})

    brand_new = tmp_path / "Kanwari-Toons_20261115_130000_91593047.txt"
    _write_utf16(
        brand_new,
        "[ 13:00:00 ] New > Electronic Hardening Charge Mindlink\r\n",
    )

    results = scan_folder(
        tmp_path,
        {"Info"},
        channels={"Kanwari-Toons"},
        file_baseline=file_baseline,
    )
    by_label = {row.item.label: row.hits for row in results}
    assert by_label["Electronic Hardening Charge"] == 1
    assert by_label["ML (Mindlink)"] == 1


def test_merge_file_baseline_anchors_new_channel_files(tmp_path: Path):
    toons = tmp_path / "Kanwari-Toons_20261115_120000_91593047.txt"
    big = tmp_path / "Bigboosts_20261115_120000_91593047.txt"
    _write_utf16(toons, "[ 12:00:00 ] A > Electronic Hardening Charge\r\n")
    _write_utf16(
        big,
        "[ 12:00:00 ] B > Electronic Hardening Charge\r\n"
        "[ 12:00:01 ] C > Electronic Hardening Charge\r\n",
    )

    baseline = capture_file_baseline(tmp_path, {"Kanwari-Toons"})
    merged = merge_file_baseline(baseline, tmp_path, {"Kanwari-Toons", "Bigboosts"})
    assert len(merged) == 2

    results = scan_folder(
        tmp_path,
        {"Info"},
        channels={"Kanwari-Toons", "Bigboosts"},
        file_baseline=merged,
    )
    assert all(row.hits == 0 for row in results)

