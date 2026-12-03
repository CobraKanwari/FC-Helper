"""Tests for boost group mappings and status colors."""

from kanwari_fc_helper.boosts import (
    GROUP_CHARGES,
    ML_LABEL,
    TRACKABLE_GROUPS,
    charges_for_groups,
    status_color,
)


def test_four_trackable_groups():
    assert TRACKABLE_GROUPS == ("Armor", "Info", "Shield", "Skirmish")
    assert set(GROUP_CHARGES) == set(TRACKABLE_GROUPS)


def test_three_charges_per_group():
    for group, charges in GROUP_CHARGES.items():
        assert len(charges) == 3, group


def test_charges_for_selected_only():
    items = charges_for_groups({"Armor"})
    labels = [i.label for i in items]
    assert "Armor Energizing Charge" in labels
    assert "Active Shielding Charge" not in labels
    assert labels[-1] == ML_LABEL


def test_all_groups_include_twelve_plus_ml():
    items = charges_for_groups(set(TRACKABLE_GROUPS))
    assert len(items) == 13  # 12 charges + ML
    assert items[-1].group == "ML"


def test_empty_groups_still_has_ml():
    items = charges_for_groups(set())
    assert len(items) == 1
    assert items[0].label == ML_LABEL


def test_status_colors():
    assert status_color(0) == "red"
    assert status_color(1) == "yellow"
    assert status_color(2) == "green"
    assert status_color(5) == "green"
