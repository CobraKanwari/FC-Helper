"""Pidgin HTML log helpers — Delve911 System field extraction."""

from __future__ import annotations

import os
import re
from pathlib import Path

# Delve911 MUC folder name under Pidgin jabber logs.
DELVE911_FOLDER_NAME = "delve911@conference.goonfleet.com.chat"

# Delve911 !bping: only the standalone "System:" field (not Formup — always C-J).
# Line-start preferred; also match mid-blob but never "Formup System:".
_PING_SYSTEM_RE = re.compile(
    r"System\s*:\s*"
    r"(?!Location\b)"
    r"([A-Za-z0-9][A-Za-z0-9\-]{0,31})",
    re.IGNORECASE,
)

_BLOCKED_SYSTEM_TOKENS = frozenset({"location", "system", "loc", "anomaly", "moon"})


def clean_html(raw_html: str) -> str:
    """Strip Pidgin HTML tags/entities; turn breaks into newlines."""
    text = re.sub(r"<br\s*/?>", "\n", raw_html, flags=re.IGNORECASE)
    text = re.sub(r"</div>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<p[^>]*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    entities = {
        "&nbsp;": " ",
        "&lt;": "<",
        "&gt;": ">",
        "&amp;": "&",
        "&quot;": '"',
    }
    for entity, char in entities.items():
        text = text.replace(entity, char)
    return text.strip()


def normalize_pidgin_text(text: str) -> str:
    """Remove zero-width/BOM characters and collapse whitespace."""
    if not text:
        return ""
    cleaned = re.sub(r"[\u200b\u200c\u200d\u2060\ufeff]", "", text)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def parse_chat_line(clean_content: str) -> tuple[str | None, str | None]:
    """Extract sender and message body from a cleaned Pidgin line."""
    s_match = re.search(r"\(\d{2}:\d{2}:\d{2}\)\s+([^:]+):", clean_content)
    if not s_match:
        return None, None
    sender = s_match.group(1).strip()
    msg_body = clean_content.split(f"{sender}:", 1)[-1].strip()
    return sender, msg_body


def extract_formup_system(text: str) -> str | None:
    """
    Return the solar system from a Delve911 ``System:`` field, or None.

    Only ``System: SHBF-V`` / ``System : F3-8X2`` — Formup is ignored
    (Formup is always C-J / C-J6MT and is not the Titan-check target).

    Accepts raw HTML or already-cleaned text; strips zero-width chars.
    """
    if not text:
        return None
    cleaned_html = clean_html(text)
    cleaned = normalize_pidgin_text(cleaned_html)
    if not cleaned:
        return None

    def _from_match(text: str, match: re.Match[str]) -> str | None:
        # Ignore "Formup System:" / "Form-up System:" — Formup is always C-J.
        before = text[: match.start()].rstrip().casefold()
        if before.endswith("formup") or before.endswith("form-up"):
            return None
        token = match.group(1).strip()
        if not token or token.casefold() in _BLOCKED_SYSTEM_TOKENS:
            return None
        return token

    # Prefer line-wise match so multi-line pings work after <br/> → \n.
    for line in cleaned_html.splitlines():
        norm = normalize_pidgin_text(line)
        for match in _PING_SYSTEM_RE.finditer(norm):
            system = _from_match(norm, match)
            if system:
                return system
    # Fallback: whole blob (single-line after normalize collapsed newlines).
    for match in _PING_SYSTEM_RE.finditer(cleaned):
        system = _from_match(cleaned, match)
        if system:
            return system
    return None


def latest_html_log_files(log_paths: list[str | Path]) -> list[Path]:
    """Return the newest ``.html`` file for each existing log folder."""
    result: list[Path] = []
    for path in log_paths:
        folder = Path(path)
        try:
            if not folder.is_dir():
                continue
            files = [
                folder / name
                for name in os.listdir(folder)
                if name.lower().endswith(".html")
            ]
            if files:
                result.append(max(files, key=lambda p: p.stat().st_mtime))
        except OSError:
            continue
    return result


def resolve_delve911_folder(selected: Path | str) -> Path | None:
    """
    Resolve a user-selected path to a folder that contains Pidgin ``.html`` logs.

    Accepts the Delve911 chat folder itself, or a parent that contains
    ``delve911@conference.goonfleet.com.chat``.
    """
    path = Path(selected)
    if not path.is_dir():
        return None
    # Direct: folder already has html logs.
    try:
        if any(name.lower().endswith(".html") for name in os.listdir(path)):
            return path
    except OSError:
        return None
    # Named Delve911 folder under selection.
    named = path / DELVE911_FOLDER_NAME
    if named.is_dir():
        return named
    # Walk one level of jabber account folders.
    try:
        for child in path.iterdir():
            if not child.is_dir():
                continue
            nested = child / DELVE911_FOLDER_NAME
            if nested.is_dir():
                return nested
            if child.name.casefold() == DELVE911_FOLDER_NAME.casefold():
                return child
    except OSError:
        return None
    return path if path.is_dir() else None


def default_pidgin_jabber_hint() -> Path | None:
    """Best-effort default under ``%APPDATA%\\.purple\\logs\\jabber``."""
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    jabber = Path(appdata) / ".purple" / "logs" / "jabber"
    return jabber if jabber.is_dir() else None


class PidginSessionMonitor:
    """Session baseline: ignore existing HTML lines; emit only new Formup systems."""

    def __init__(self) -> None:
        self.folder: Path | None = None
        self.known_hashes: set[int] = set()
        self._baseline_ready = False
        self.last_formup: str | None = None

    def set_folder(self, folder: Path | None) -> None:
        resolved = resolve_delve911_folder(folder) if folder is not None else None
        if resolved != self.folder:
            self.folder = resolved
            self.known_hashes.clear()
            self._baseline_ready = False

    def reset_baseline(self) -> None:
        self.known_hashes.clear()
        self._baseline_ready = False

    def _read_html_lines(self) -> list[str]:
        if self.folder is None:
            return []
        lines: list[str] = []
        for f_path in latest_html_log_files([self.folder]):
            try:
                content = f_path.read_bytes().decode("utf-8", errors="ignore")
            except OSError:
                continue
            for line in content.splitlines():
                raw = line.strip()
                if raw:
                    lines.append(raw)
        return lines

    def capture_baseline(self) -> None:
        self.known_hashes = {hash(line) for line in self._read_html_lines()}
        self._baseline_ready = True

    def peek_latest_system(self) -> str | None:
        """Newest extractable ``System:`` value in the current log files."""
        latest: str | None = None
        for line in self._read_html_lines():
            system = extract_formup_system(line)
            if system:
                latest = system
        return latest

    def poll_new_formups(self) -> list[str]:
        """
        Return ``System:`` values found only on lines unseen in this session.

        First call after folder set captures baseline and returns [].
        """
        if self.folder is None:
            return []
        if not self._baseline_ready:
            self.capture_baseline()
            return []

        found: list[str] = []
        for line in self._read_html_lines():
            h = hash(line)
            if h in self.known_hashes:
                continue
            system = extract_formup_system(line)
            # Only burn the line once handled; ping-like failures retry next poll
            # until parsed or clearly not a system ping.
            if system:
                self.known_hashes.add(h)
                found.append(system)
                self.last_formup = system
            elif not _looks_like_system_ping(line):
                self.known_hashes.add(h)
        return found


def _looks_like_system_ping(line: str) -> bool:
    norm = normalize_pidgin_text(clean_html(line)).casefold()
    return "system:" in norm or "!bping" in norm
