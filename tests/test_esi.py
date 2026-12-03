"""ESI client tests — mocked locally; live optional if online."""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest

from kanwari_fc_helper import esi
from kanwari_fc_helper.systems import SystemPos


@pytest.fixture
def esi_home(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    esi.clear_cache_for_tests()
    yield tmp_path
    esi.clear_cache_for_tests()


def _write_name_cache(names: dict[str, int]) -> None:
    path = esi._cache_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"names": names, "positions": {}}),
        encoding="utf-8",
    )


def test_name_index_ready_requires_full_cache(esi_home):
    assert esi.name_index_ready() is False
    _write_name_cache({"Jita": 30000142})
    assert esi.name_index_ready() is False
    names = {f"System{i:04d}": 30_000_000 + i for i in range(esi.MIN_NAME_INDEX)}
    _write_name_cache(names)
    assert esi.name_index_ready() is True
    assert esi.name_index_ready(min_names=esi.MIN_NAME_INDEX + 1) is False


def test_ensure_name_index_refreshes_partial_cache(esi_home):
    _write_name_cache({"Jita": 30000142})

    def fake_request(method, path, body=None):
        if method == "GET" and path == "/universe/systems/":
            return [30000142, 30004759]
        if method == "POST" and path == "/universe/names/":
            return [
                {"id": 30000142, "name": "Jita", "category": "solar_system"},
                {"id": 30004759, "name": "C-J6MT", "category": "solar_system"},
            ]
        raise AssertionError(f"unexpected request {method} {path}")

    with patch("kanwari_fc_helper.esi._request", side_effect=fake_request):
        # Patch threshold so the tiny fixture counts as "full" after refresh.
        with patch.object(esi, "MIN_NAME_INDEX", 2):
            resolved = esi.ensure_name_index()
    assert resolved["Jita"] == 30000142
    assert resolved["C-J6MT"] == 30004759


def test_search_systems_uses_cache(esi_home):
    # Simulate a full-enough name index so search stays offline.
    names = {f"System{i:04d}": 30_000_000 + i for i in range(120)}
    names["Jita"] = 30000142
    names["Jita Clone Yard"] = 1
    _write_name_cache(names)

    with patch("kanwari_fc_helper.esi._request") as req:
        hits = esi.search_systems("Ji", limit=10)
        req.assert_not_called()
    hit_names = [n for _i, n in hits]
    assert "Jita" in hit_names
    assert hit_names[0].casefold().startswith("ji")


def test_search_systems_hyphen_and_prefix(esi_home):
    names = {f"System{i:04d}": 30_000_000 + i for i in range(120)}
    names["C-J6MT"] = 30004759
    names["1DQ1-A"] = 30004712
    names["Jita"] = 30000142
    _write_name_cache(names)

    with patch("kanwari_fc_helper.esi._request") as req:
        cj = [n for _i, n in esi.search_systems("C-J", limit=10)]
        dq = [n for _i, n in esi.search_systems("1DQ", limit=10)]
        ji = [n for _i, n in esi.search_systems("Jita", limit=10)]
        req.assert_not_called()
    assert "C-J6MT" in cj
    assert cj[0].casefold().startswith("c-j")
    assert "1DQ1-A" in dq
    assert "Jita" in ji


def test_get_system_uses_cached_position(esi_home):
    cache = {
        "names": {"Jita": 30000142},
        "positions": {
            "30000142": {
                "name": "Jita",
                "x": 1.0,
                "y": 2.0,
                "z": 3.0,
            }
        },
    }
    path = esi._cache_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cache), encoding="utf-8")

    pos = esi.get_system(30000142)
    assert pos == SystemPos(30000142, "Jita", 1.0, 2.0, 3.0)


def test_offline_raises_german_message(esi_home):
    with patch(
        "kanwari_fc_helper.esi.urllib.request.urlopen",
        side_effect=TimeoutError("timed out"),
    ):
        with pytest.raises(esi.EsiOfflineError) as exc:
            esi._request("GET", "/universe/systems/")
    assert "Keine Verbindung zu ESI" in str(exc.value)


@pytest.mark.integration
def test_live_resolve_jita_optional():
    """Optional live ESI call — skip when offline."""
    try:
        pos = esi.resolve_system_by_name("Jita")
    except esi.EsiOfflineError:
        pytest.skip("ESI offline")
    assert pos.system_id == 30000142
    assert pos.name == "Jita"
    assert abs(pos.x) > 0 or abs(pos.y) > 0 or abs(pos.z) > 0
