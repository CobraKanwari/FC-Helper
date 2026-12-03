"""EVE Online Command Burst boost groups and charge names."""

from __future__ import annotations

from dataclasses import dataclass

# Checkbox-trackable groups (Armor, Info, Shield, Skirmish).
GROUP_CHARGES: dict[str, tuple[str, ...]] = {
    "Armor": (
        "Armor Energizing Charge",
        "Armor Reinforcement Charge",
        "Rapid Repair Charge",
    ),
    "Info": (
        "Electronic Hardening Charge",
        "Electronic Superiority Charge",
        "Sensor Optimization Charge",
    ),
    "Shield": (
        "Active Shielding Charge",
        "Shield Extension Charge",
        "Shield Harmonizing Charge",
    ),
    "Skirmish": (
        "Evasive Maneuvers Charge",
        "Interdiction Maneuvers Charge",
        "Rapid Deployment Charge",
    ),
}

TRACKABLE_GROUPS: tuple[str, ...] = ("Armor", "Info", "Shield", "Skirmish")

# Mindlink is always scanned/displayed; not a per-group track checkbox.
ML_LABEL = "ML (Mindlink)"
# Display/search helpers; live matching also accepts standalone "ML"/"ml" via contributions.
ML_SEARCH_TERMS: tuple[str, ...] = ("Mindlink", "ML", "ml")



@dataclass(frozen=True)
class BoostItem:
    """One display row: group key, label shown in UI, strings to count in logs."""

    group: str
    label: str
    search_terms: tuple[str, ...]


def charges_for_groups(selected_groups: set[str] | frozenset[str]) -> list[BoostItem]:
    """Return BoostItems for checked groups, in stable UI order, plus ML."""
    items: list[BoostItem] = []
    for group in TRACKABLE_GROUPS:
        if group not in selected_groups:
            continue
        for charge in GROUP_CHARGES[group]:
            items.append(BoostItem(group=group, label=charge, search_terms=(charge,)))
    items.append(
        BoostItem(group="ML", label=ML_LABEL, search_terms=ML_SEARCH_TERMS)
    )
    return items


def status_color(hit_count: int) -> str:
    """Map hit count to status color name: red / yellow / green."""
    if hit_count <= 0:
        return "red"
    if hit_count == 1:
        return "yellow"
    return "green"
