"""Per-player boost contributions from EVE chat lines."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import NamedTuple

from .boosts import GROUP_CHARGES, ML_LABEL, BoostItem, status_color


# [ 2026.11.15 12:47:38 ] Cobra Kanwari > Armor Energizing Charge + ml
CHAT_LINE_RE = re.compile(
    r"^\[\s*(?P<ts>[^\]]+)\]\s*(?P<speaker>[^>]+)\s*>\s*(?P<body>.*)$"
)

# Standalone ML / ml / Mindlink (not part of a longer word).
ML_TOKEN_RE = re.compile(r"(?i)(?<![A-Za-z0-9_])(?:ml|mindlink)(?![A-Za-z0-9_])")


@dataclass(frozen=True)
class PlayerOffer:
    """Latest boost-relevant post from one speaker."""

    speaker: str
    charges: frozenset[str]
    has_ml: bool


class ScanRow(NamedTuple):
    """One coverage row for the UI (indexable like a tuple)."""

    item: BoostItem
    hits: int
    color: str
    ml_count: int = 0
    # How many times this charge/ML appeared in channel messages (session).
    total_links: int = 0


def all_charge_labels() -> tuple[str, ...]:
    labels: list[str] = []
    for charges in GROUP_CHARGES.values():
        labels.extend(charges)
    return tuple(labels)


def message_has_ml(body: str) -> bool:
    """True if the chat body mentions Mindlink / ML as its own token."""
    return ML_TOKEN_RE.search(body) is not None


def charges_in_body(body: str, charge_labels: tuple[str, ...] | list[str]) -> set[str]:
    """Unique charge names present in body (each charge at most once per message)."""
    found: set[str] = set()
    for label in charge_labels:
        if label in body:
            found.add(label)
    return found


def parse_chat_line(line: str) -> tuple[str, str, str] | None:
    """Return (timestamp, speaker, body) or None if not a player chat line."""
    match = CHAT_LINE_RE.match(line.strip())
    if not match:
        return None
    return (
        match.group("ts").strip(),
        match.group("speaker").strip(),
        match.group("body"),
    )


def collect_player_offers(
    text: str,
    charge_labels: tuple[str, ...] | list[str] | None = None,
) -> dict[str, PlayerOffer]:
    """
    Build the latest boost offer per speaker.

    Processing order = log order. A later boost-relevant message from the same
    speaker fully replaces their previous charges/ML (first links are dropped).
    Duplicate charge names in one message count once.
    """
    labels = tuple(charge_labels) if charge_labels is not None else all_charge_labels()
    offers: dict[str, PlayerOffer] = {}
    for raw in text.splitlines():
        parsed = parse_chat_line(raw.replace("\ufeff", ""))
        if parsed is None:
            continue
        _ts, speaker, body = parsed
        if not speaker:
            continue
        charges = charges_in_body(body, labels)
        has_ml = message_has_ml(body)
        if not charges and not has_ml:
            continue
        # Replace prior contribution from this player entirely.
        offers[speaker] = PlayerOffer(
            speaker=speaker,
            charges=frozenset(charges),
            has_ml=has_ml,
        )
    return offers


def count_total_links(
    text: str,
    charge_labels: tuple[str, ...] | list[str] | None = None,
) -> dict[str, int]:
    """
    Count how often each charge appears in channel messages (session text).

    One message with the same charge named once contributes 1, regardless of
    later replacement for coverage. Also counts ML under key ``__ml__``.
    """
    labels = tuple(charge_labels) if charge_labels is not None else all_charge_labels()
    totals: dict[str, int] = {label: 0 for label in labels}
    totals["__ml__"] = 0
    for raw in text.splitlines():
        parsed = parse_chat_line(raw.replace("\ufeff", ""))
        if parsed is None:
            continue
        _ts, speaker, body = parsed
        if not speaker:
            continue
        for label in charges_in_body(body, labels):
            totals[label] = totals.get(label, 0) + 1
        if message_has_ml(body):
            totals["__ml__"] = totals.get("__ml__", 0) + 1
    return totals


def scan_rows_from_text(
    text: str,
    items: list[BoostItem],
) -> list[ScanRow]:
    """Aggregate unique-player coverage (+ ML-with-charge) for display items."""
    # Always detect all known charges in messages so replacement works even when
    # some groups are unchecked (unchecked rows simply omitted from output).
    offers = collect_player_offers(text, all_charge_labels())
    totals = count_total_links(text, all_charge_labels())

    rows: list[ScanRow] = []
    for item in items:
        if item.group == "ML":
            hits = sum(1 for offer in offers.values() if offer.has_ml)
            rows.append(
                ScanRow(
                    item=item,
                    hits=hits,
                    color=status_color(hits),
                    ml_count=hits,
                    total_links=totals.get("__ml__", 0),
                )
            )
            continue
        holders = [offer for offer in offers.values() if item.label in offer.charges]
        hits = len(holders)
        ml_count = sum(1 for offer in holders if offer.has_ml)
        rows.append(
            ScanRow(
                item=item,
                hits=hits,
                color=status_color(hits),
                ml_count=ml_count,
                total_links=totals.get(item.label, 0),
            )
        )
    return rows


def format_charge_label(row: ScanRow) -> str:
    """UI text: Charge (Spieler) gesamt N [, (M ML)]."""
    total = int(row.total_links)
    if row.item.group == "ML":
        return f"  {ML_LABEL}  ({row.hits}) gesamt {total}"
    base = f"  {row.item.label}  ({row.hits}) gesamt {total}"
    if row.ml_count > 0:
        return f"{base} ({row.ml_count} ML)"
    return base
