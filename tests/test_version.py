"""Tests for version bump rules."""

import pytest

from kanwari_fc_helper.version import VERSION, bump_version, format_version, parse_version


def test_current_version_format():
    parts = parse_version(VERSION)
    assert len(parts) == 4
    assert all(0 <= n <= 9 for n in parts)


def test_bump_simple():
    assert bump_version("1.0.0.0") == "1.0.0.1"
    assert bump_version("1.0.0.8") == "1.0.0.9"


def test_bump_carry():
    # At 9 → reset digit to 1 and increment left (1.0.0.9 → 1.0.1.1).
    assert bump_version("1.0.0.9") == "1.0.1.1"
    assert bump_version("1.0.9.9") == "1.1.1.1"
    assert bump_version("1.9.9.9") == "2.1.1.1"


def test_parse_rejects_bad():
    with pytest.raises(ValueError):
        parse_version("1.0.0")
    with pytest.raises(ValueError):
        parse_version("1.0.0.10")
    with pytest.raises(ValueError):
        format_version([1, 0, 0])


def test_overflow():
    with pytest.raises(ValueError):
        bump_version("9.9.9.9")
