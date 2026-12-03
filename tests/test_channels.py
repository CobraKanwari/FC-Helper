"""Tests for boost channel matching and merge."""

from pathlib import Path

from kanwari_fc_helper.channels import (
    PRESET_CHANNELS,
    channel_matches,
    channel_name_from_log_path,
    is_log_for_channels,
    merge_channels,
    normalize_channel_name,
)


def test_preset_channels_match_dropdown():
    assert "Bigboosts" in PRESET_CHANNELS
    assert "Awesomeboosts" in PRESET_CHANNELS
    assert "-- None --" not in PRESET_CHANNELS


def test_normalize_strips_in_use():
    assert normalize_channel_name("Bigboosts [In use]") == "Bigboosts"
    assert normalize_channel_name("  Littleboosts  ") == "Littleboosts"


def test_channel_name_from_log_path():
    path = Path("Bigboosts_20261115_120000.txt")
    assert channel_name_from_log_path(path) == "Bigboosts"
    assert channel_name_from_log_path(Path("Fleet.txt")) == "Fleet"


def test_channel_name_from_log_path_with_character_id():
    path = Path("Kanwari-Toons_20261115_114346_91593047.txt")
    assert channel_name_from_log_path(path) == "Kanwari-Toons"
    assert (
        channel_name_from_log_path(Path("bigboosts_20260207_093409_1319140135.txt"))
        == "bigboosts"
    )


def test_is_log_for_channels_case_insensitive():
    path = Path("bigboosts_20261115_120000.txt")
    assert is_log_for_channels(path, {"Bigboosts"})
    assert not is_log_for_channels(path, {"Littleboosts"})
    assert not is_log_for_channels(path, set())


def test_is_log_for_channels_with_character_id_suffix():
    kanwari = Path("Kanwari-Toons_20261115_114346_91593047.txt")
    bigboosts = Path("bigboosts_20260207_093409_1319140135.txt")
    assert is_log_for_channels(kanwari, {"Kanwari-Toons"})
    assert is_log_for_channels(bigboosts, {"Bigboosts"})
    assert not is_log_for_channels(kanwari, {"Bigboosts"})


def test_channel_matches():
    assert channel_matches("Bigboosts", "bigboosts")
    assert channel_matches("Bigboosts [In use]", "Bigboosts")


def test_merge_channels():
    merged = merge_channels({"Bigboosts"}, ["MyFleetBoosts", " bigboosts "])
    assert merged == {"Bigboosts", "MyFleetBoosts"}
