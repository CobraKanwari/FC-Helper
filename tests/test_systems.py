"""Unit tests for light-year distance and Titan range checks."""

from kanwari_fc_helper.systems import (
    DEFAULT_TITAN_RANGE_LY,
    FIXED_START_SYSTEM,
    LY_IN_METERS,
    TITAN_SKILLS_LEVEL,
    SystemPos,
    distance_ly,
    format_distance_ly_de,
    in_titan_range,
)


def _pos(sid: int, name: str, x: float, y: float, z: float) -> SystemPos:
    return SystemPos(system_id=sid, name=name, x=x, y=y, z=z)


def test_distance_ly_zero_same_system():
    a = _pos(1, "A", 0.0, 0.0, 0.0)
    assert distance_ly(a, a) == 0.0


def test_distance_ly_one_ly_along_x():
    a = _pos(1, "A", 0.0, 0.0, 0.0)
    b = _pos(2, "B", LY_IN_METERS, 0.0, 0.0)
    assert abs(distance_ly(a, b) - 1.0) < 1e-9


def test_distance_ly_3d():
    # 3-4-5 triangle in LY units → 5 LY
    a = _pos(1, "A", 0.0, 0.0, 0.0)
    b = _pos(2, "B", 3.0 * LY_IN_METERS, 4.0 * LY_IN_METERS, 0.0)
    assert abs(distance_ly(a, b) - 5.0) < 1e-9


def test_in_titan_range_default_inside():
    origin = _pos(1, "Origin", 0.0, 0.0, 0.0)
    target = _pos(2, "Near", 5.9 * LY_IN_METERS, 0.0, 0.0)
    ok, dist = in_titan_range(origin, target)
    assert ok is True
    assert abs(dist - 5.9) < 1e-9
    assert DEFAULT_TITAN_RANGE_LY == 6.0


def test_in_titan_range_default_outside():
    origin = _pos(1, "Origin", 0.0, 0.0, 0.0)
    target = _pos(2, "Far", 6.1 * LY_IN_METERS, 0.0, 0.0)
    ok, dist = in_titan_range(origin, target)
    assert ok is False
    assert abs(dist - 6.1) < 1e-9


def test_in_titan_range_custom_max():
    origin = _pos(1, "Origin", 0.0, 0.0, 0.0)
    target = _pos(2, "Mid", 7.0 * LY_IN_METERS, 0.0, 0.0)
    ok_short, _ = in_titan_range(origin, target, max_ly=6.0)
    ok_long, dist = in_titan_range(origin, target, max_ly=7.0)
    assert ok_short is False
    assert ok_long is True
    assert abs(dist - 7.0) < 1e-9


def test_in_titan_range_exact_boundary():
    origin = _pos(1, "Origin", 0.0, 0.0, 0.0)
    target = _pos(2, "Edge", 6.0 * LY_IN_METERS, 0.0, 0.0)
    ok, dist = in_titan_range(origin, target, max_ly=6.0)
    assert ok is True
    assert abs(dist - 6.0) < 1e-9


def test_fixed_start_and_skills_range():
    assert FIXED_START_SYSTEM == "C-J6MT"
    assert TITAN_SKILLS_LEVEL == 5
    assert DEFAULT_TITAN_RANGE_LY == 6.0


def test_format_distance_ly_de():
    assert format_distance_ly_de(5.9) == "5,90"
    assert format_distance_ly_de(6.0, digits=1) == "6,0"
    assert format_distance_ly_de(0) == "0,00"
