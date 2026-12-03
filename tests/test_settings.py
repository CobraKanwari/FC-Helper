"""Tests for persisted settings (log folder)."""

from pathlib import Path

from kanwari_fc_helper import settings


def test_set_and_get_log_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    folder = tmp_path / "eve_logs"
    folder.mkdir()

    assert settings.get_log_folder() is None
    settings.set_log_folder(folder)
    loaded = settings.get_log_folder()
    assert loaded == folder
    assert settings.settings_path() == tmp_path / "Kanwari FC Helper" / "settings.json"
    assert settings.settings_path().is_file()


def test_missing_folder_returns_none(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    settings.set_log_folder(tmp_path / "does_not_exist")
    assert settings.get_log_folder() is None


def test_set_and_get_pidgin_log_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    folder = tmp_path / "pidgin_delve911"
    folder.mkdir()

    assert settings.get_pidgin_log_folder() is None
    settings.set_pidgin_log_folder(folder)
    loaded = settings.get_pidgin_log_folder()
    assert loaded == folder
    data = settings.load_settings()
    assert data.get("pidgin_log_folder") == str(folder)


def test_missing_pidgin_folder_returns_none(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    settings.set_pidgin_log_folder(tmp_path / "does_not_exist")
    assert settings.get_pidgin_log_folder() is None


def test_corrupt_settings_ignored(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    path = settings.settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not-json", encoding="utf-8")
    assert settings.load_settings() == {}
    assert settings.get_log_folder() is None


def test_custom_and_preset_channels(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert "Bigboosts" in settings.get_preset_channels_enabled()
    settings.set_preset_channels_enabled({"Bigboosts", "Littleboosts"})
    assert settings.get_preset_channels_enabled() == {"Bigboosts", "Littleboosts"}

    settings.add_custom_channel(" MyFleetBoosts ")
    settings.add_custom_channel("MyFleetBoosts")
    assert settings.get_custom_channels() == ["MyFleetBoosts"]
    settings.remove_custom_channel("MyFleetBoosts")
    assert settings.get_custom_channels() == []

