"""Per-player contribution / ML rules."""

from kanwari_fc_helper.boosts import charges_for_groups
from kanwari_fc_helper.contributions import (
    collect_player_offers,
    format_charge_label,
    message_has_ml,
    scan_rows_from_text,
)


def test_same_player_same_charge_twice_counts_once():
    text = "\n".join(
        [
            "[ 12:00:01 ] Booster > Armor Energizing Charge",
            "[ 12:00:02 ] Booster > Armor Energizing Charge",
        ]
    )
    rows = scan_rows_from_text(text, charges_for_groups({"Armor"}))
    by = {r.item.label: r for r in rows}
    assert by["Armor Energizing Charge"].hits == 1
    assert by["Armor Energizing Charge"].color == "yellow"
    # Coverage = unique players; gesamt = every link post in the channel.
    assert by["Armor Energizing Charge"].total_links == 2
    label = format_charge_label(by["Armor Energizing Charge"])
    assert "(1)" in label
    assert "gesamt 2" in label


def test_total_links_counts_every_message_even_after_replace():
    text = "\n".join(
        [
            "[ 12:00:01 ] Booster > Armor Energizing Charge",
            "[ 12:00:02 ] Other > Armor Energizing Charge",
            "[ 12:00:03 ] Booster > Shield Extension Charge",
        ]
    )
    rows = scan_rows_from_text(text, charges_for_groups({"Armor", "Shield"}))
    by = {r.item.label: r for r in rows}
    # Booster replaced Armor → only Other still covers Armor (1 player).
    assert by["Armor Energizing Charge"].hits == 1
    assert by["Armor Energizing Charge"].total_links == 2
    assert by["Shield Extension Charge"].hits == 1
    assert by["Shield Extension Charge"].total_links == 1


def test_later_post_replaces_earlier_links():
    text = "\n".join(
        [
            "[ 12:00:01 ] Booster > Armor Energizing Charge Rapid Repair Charge",
            "[ 12:00:05 ] Booster > Shield Extension Charge",
        ]
    )
    rows = scan_rows_from_text(text, charges_for_groups({"Armor", "Shield"}))
    by = {r.item.label: r.hits for r in rows}
    assert by["Armor Energizing Charge"] == 0
    assert by["Rapid Repair Charge"] == 0
    assert by["Shield Extension Charge"] == 1


def test_ml_token_and_mindlink_count():
    assert message_has_ml("Armor Energizing Charge + ml")
    assert message_has_ml("ML")
    assert message_has_ml("Mindlink fitted")
    assert not message_has_ml("normal chat")

    text = "\n".join(
        [
            "[ 12:00:01 ] A > Armor Energizing Charge ml",
            "[ 12:00:02 ] B > Shield Extension Charge",
            "[ 12:00:03 ] C > ml",
        ]
    )
    rows = scan_rows_from_text(text, charges_for_groups({"Armor", "Shield"}))
    by = {r.item.label: r for r in rows}
    assert by["ML (Mindlink)"].hits == 2
    assert by["Armor Energizing Charge"].hits == 1
    assert by["Armor Energizing Charge"].ml_count == 1
    assert by["Shield Extension Charge"].ml_count == 0
    assert "(1 ML)" in format_charge_label(by["Armor Energizing Charge"])


def test_two_players_same_charge_is_green():
    text = "\n".join(
        [
            "[ 12:00:01 ] A > Armor Energizing Charge",
            "[ 12:00:02 ] B > Armor Energizing Charge",
        ]
    )
    rows = scan_rows_from_text(text, charges_for_groups({"Armor"}))
    by = {r.item.label: r for r in rows}
    assert by["Armor Energizing Charge"].hits == 2
    assert by["Armor Energizing Charge"].color == "green"


def test_collect_offers_keys_by_speaker():
    text = "[ 12:00:01 ] Cobra Kanwari > Electronic Hardening Charge ML\n"
    offers = collect_player_offers(text)
    assert "Cobra Kanwari" in offers
    assert "Electronic Hardening Charge" in offers["Cobra Kanwari"].charges
    assert offers["Cobra Kanwari"].has_ml
