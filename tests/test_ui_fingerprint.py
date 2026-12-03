"""Coverage UI fingerprint skips needless redraws."""

from kanwari_fc_helper.app import KanwariFCHelperApp
from kanwari_fc_helper.boosts import BoostItem
from kanwari_fc_helper.contributions import ScanRow


def test_ui_fingerprint_stable_for_same_rows():
    item = BoostItem(group="Armor", label="Armor Energizing Charge", search_terms=("Armor Energizing Charge",))
    row = ScanRow(item=item, hits=1, color="yellow", ml_count=0, total_links=2)
    a = KanwariFCHelperApp._ui_fingerprint([row], {"Armor"}, {"Bigboosts"})
    b = KanwariFCHelperApp._ui_fingerprint([row], {"Armor"}, {"Bigboosts"})
    assert a == b


def test_ui_fingerprint_changes_when_hits_change():
    item = BoostItem(group="Armor", label="Armor Energizing Charge", search_terms=("Armor Energizing Charge",))
    r1 = ScanRow(item=item, hits=1, color="yellow", ml_count=0, total_links=1)
    r2 = ScanRow(item=item, hits=2, color="green", ml_count=0, total_links=2)
    a = KanwariFCHelperApp._ui_fingerprint([r1], {"Armor"}, {"Bigboosts"})
    b = KanwariFCHelperApp._ui_fingerprint([r2], {"Armor"}, {"Bigboosts"})
    assert a != b
