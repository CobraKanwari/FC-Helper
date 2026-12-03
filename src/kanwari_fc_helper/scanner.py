"""Scan EVE Online log files for command-burst charge strings."""

from __future__ import annotations

import sys
from pathlib import Path

from .boosts import BoostItem, charges_for_groups, status_color
from .channels import is_log_for_channels
from .contributions import ScanRow, scan_rows_from_text


LOG_EXTENSIONS = {".txt", ".log"}

# CreateFile share flags so EVE can keep the active log open while we read.
_GENERIC_READ = 0x80000000
_FILE_SHARE_READ = 0x00000001
_FILE_SHARE_WRITE = 0x00000002
_FILE_SHARE_DELETE = 0x00000004
_OPEN_EXISTING = 3
_FILE_ATTRIBUTE_NORMAL = 0x80
_INVALID_HANDLE_VALUE = -1


def iter_log_files(folder: Path) -> list[Path]:
    """Collect readable log files under folder (recursive)."""
    if not folder.is_dir():
        return []
    files: list[Path] = []
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.suffix.lower() in LOG_EXTENSIONS:
            files.append(path)
    return files


def iter_channel_log_files(
    folder: Path,
    channels: set[str] | frozenset[str],
) -> list[Path]:
    """Log files whose EVE channel name matches one of the selected channels."""
    return [path for path in iter_log_files(folder) if is_log_for_channels(path, channels)]


def count_term_hits(text: str, term: str) -> int:
    """Count non-overlapping case-sensitive occurrences of term in text."""
    if not term:
        return 0
    count = 0
    start = 0
    while True:
        idx = text.find(term, start)
        if idx < 0:
            break
        count += 1
        start = idx + len(term)
    return count


def count_hits_in_text(text: str, item: BoostItem) -> int:
    """Sum hits for all search terms of a boost item."""
    return sum(count_term_hits(text, term) for term in item.search_terms)


def normalize_log_line(line: str) -> str:
    """Strip BOM characters and surrounding whitespace from one chat line."""
    return line.replace("\ufeff", "").strip()


def dedupe_log_text(text: str) -> str:
    """
    Collapse duplicate chat lines (order-preserving).

    Multiple alts in the same channel write the same EVE message into separate
    ``Channel_*_CharID.txt`` files. Concatenating those deltas would otherwise
    double-count a single linked charge.
    """
    if not text:
        return ""
    seen: set[str] = set()
    unique: list[str] = []
    for raw_line in text.splitlines():
        line = normalize_log_line(raw_line)
        if not line or line in seen:
            continue
        seen.add(line)
        unique.append(line)
    return "\n".join(unique)


def _read_windows_shared(path: Path) -> bytes:
    """
    Read a file via CreateFileW with READ|WRITE|DELETE share modes.

    EVE keeps the active channel log open for append; exclusive opens fail.
    Falls back to plain open() if CreateFile is unavailable.
    """
    try:
        import ctypes
        from ctypes import wintypes
    except ImportError:
        with open(path, "rb") as handle:
            return handle.read()

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    CreateFileW = kernel32.CreateFileW
    CreateFileW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    CreateFileW.restype = wintypes.HANDLE

    GetFileSizeEx = kernel32.GetFileSizeEx
    GetFileSizeEx.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_longlong)]
    GetFileSizeEx.restype = wintypes.BOOL

    ReadFile = kernel32.ReadFile
    ReadFile.argtypes = [
        wintypes.HANDLE,
        wintypes.LPVOID,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
        wintypes.LPVOID,
    ]
    ReadFile.restype = wintypes.BOOL

    CloseHandle = kernel32.CloseHandle
    CloseHandle.argtypes = [wintypes.HANDLE]
    CloseHandle.restype = wintypes.BOOL

    handle = CreateFileW(
        str(path),
        _GENERIC_READ,
        _FILE_SHARE_READ | _FILE_SHARE_WRITE | _FILE_SHARE_DELETE,
        None,
        _OPEN_EXISTING,
        _FILE_ATTRIBUTE_NORMAL,
        None,
    )
    if handle in (None, wintypes.HANDLE(_INVALID_HANDLE_VALUE).value, _INVALID_HANDLE_VALUE):
        # Fallback: Python open also uses permissive share on modern Windows.
        with open(path, "rb") as fh:
            return fh.read()

    try:
        size_ll = ctypes.c_longlong(0)
        if not GetFileSizeEx(handle, ctypes.byref(size_ll)):
            raise OSError(f"GetFileSizeEx failed for {path}")
        size = int(size_ll.value)
        if size <= 0:
            return b""
        buf = (ctypes.c_char * size)()
        read_total = 0
        while read_total < size:
            chunk = wintypes.DWORD(0)
            ok = ReadFile(
                handle,
                ctypes.byref(buf, read_total),
                size - read_total,
                ctypes.byref(chunk),
                None,
            )
            if not ok or chunk.value == 0:
                break
            read_total += chunk.value
        return bytes(buf[:read_total])
    finally:
        CloseHandle(handle)


def read_log_bytes(path: Path) -> bytes:
    """
    Read raw log bytes.

    On Windows uses CreateFile with FILE_SHARE_READ|WRITE|DELETE so the live
    EVE log remains readable while the client has it open for append.
    """
    if sys.platform == "win32":
        return _read_windows_shared(path)
    with open(path, "rb") as handle:
        return handle.read()


def detect_log_encoding(raw: bytes) -> str:
    """Pick a decode codec for EVE chat logs (UTF-16 LE/BE or UTF-8)."""
    if raw.startswith(b"\xff\xfe"):
        return "utf-16-le"
    if raw.startswith(b"\xfe\xff"):
        return "utf-16-be"
    if raw.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    # UTF-16 without BOM is uncommon for EVE, but null-byte density is a hint.
    sample = raw[:64]
    if sample and sample[1:2] == b"\x00" and b"\x00" in sample[1::2]:
        return "utf-16-le"
    return "utf-8"


def decode_log_bytes(raw: bytes) -> str:
    """Decode log bytes with BOM / heuristic encoding detection."""
    if not raw:
        return ""
    encoding = detect_log_encoding(raw)
    return raw.decode(encoding, errors="ignore")


def decode_log_slice(full_raw: bytes, offset: int, delta: bytes) -> str:
    """
    Decode bytes starting at offset within a log file.

    offset==0 uses normal BOM detection. Mid-file slices inherit encoding from
    the file header and align to 2 bytes for UTF-16.
    """
    if not delta:
        return ""
    if offset <= 0:
        return decode_log_bytes(delta)

    encoding = detect_log_encoding(full_raw[:4] if full_raw else delta)
    slice_bytes = delta
    if encoding.startswith("utf-16") and offset % 2 == 1:
        # Odd baseline (corrupt/truncated) — drop one byte to re-align.
        slice_bytes = delta[1:]
        if not slice_bytes:
            return ""
    # Mid-file: no BOM in the slice; use bare utf-16-le/be or utf-8.
    if encoding == "utf-8-sig":
        encoding = "utf-8"
    return slice_bytes.decode(encoding, errors="ignore")


def read_log_text(path: Path) -> str:
    """Read one EVE chat log as text (UTF-16 or UTF-8)."""
    return decode_log_bytes(read_log_bytes(path))


def _file_key(path: Path) -> str:
    """Stable dict key for a log path."""
    try:
        return str(path.resolve())
    except OSError:
        return str(path)


def capture_file_baseline(
    folder: Path | str | None,
    channels: set[str] | frozenset[str] | None = None,
) -> dict[str, int]:
    """
    Record byte size of each matched log file as a session baseline.

    Later scans only count charge hits in bytes appended after these sizes
    (and full content of brand-new files not listed here).
    """
    baseline: dict[str, int] = {}
    if folder is None:
        return baseline
    root = Path(folder)
    if not root.is_dir():
        return baseline
    if channels is None:
        paths = iter_log_files(root)
    else:
        paths = iter_channel_log_files(root, channels)
    for path in paths:
        try:
            baseline[_file_key(path)] = path.stat().st_size
        except OSError:
            continue
    return baseline


def merge_file_baseline(
    baseline: dict[str, int],
    folder: Path | str | None,
    channels: set[str] | frozenset[str] | None = None,
) -> dict[str, int]:
    """
    Anchor newly matched files at their current size.

    Used when enabling a channel mid-session so historical content does not
    appear as new. Brand-new files that appear during monitoring are *not*
    merged here — they stay absent so their content counts from offset 0.
    """
    merged = dict(baseline)
    if folder is None:
        return merged
    root = Path(folder)
    if not root.is_dir():
        return merged
    if channels is None:
        paths = iter_log_files(root)
    else:
        paths = iter_channel_log_files(root, channels)
    for path in paths:
        key = _file_key(path)
        if key in merged:
            continue
        try:
            merged[key] = path.stat().st_size
        except OSError:
            continue
    return merged


def read_logs_delta(
    folder: Path,
    file_baseline: dict[str, int],
    channels: set[str] | frozenset[str] | None = None,
) -> str:
    """
    Concatenate only new bytes since file_baseline for matched logs.

    Files absent from baseline are treated as brand-new (offset 0 → full read).
    """
    if channels is None:
        paths = iter_log_files(folder)
    else:
        paths = iter_channel_log_files(folder, channels)

    chunks: list[str] = []
    for path in paths:
        key = _file_key(path)
        offset = int(file_baseline.get(key, 0))
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size <= offset:
            continue
        try:
            raw = read_log_bytes(path)
        except OSError:
            continue
        if len(raw) <= offset:
            continue
        delta = raw[offset:]
        text = decode_log_slice(raw, offset, delta)
        if text:
            chunks.append(text)
    return dedupe_log_text("\n".join(chunks))


def read_logs_combined(
    folder: Path,
    channels: set[str] | frozenset[str] | None = None,
) -> str:
    """
    Concatenate contents of log files under folder.

    Encoding is detected per file (UTF-16 LE with BOM is typical for EVE).
    If channels is provided, only logs for those channel names are read.
    An empty channels set yields empty text.
    Duplicate lines across files are collapsed before counting.
    """
    if channels is None:
        paths = iter_log_files(folder)
    else:
        paths = iter_channel_log_files(folder, channels)

    chunks: list[str] = []
    for path in paths:
        try:
            chunks.append(read_log_text(path))
        except OSError:
            continue
    return dedupe_log_text("\n".join(chunks))


def scan_folder(
    folder: Path | str | None,
    selected_groups: set[str] | frozenset[str],
    channels: set[str] | frozenset[str] | None = None,
    file_baseline: dict[str, int] | None = None,
) -> list[ScanRow]:
    """
    Scan channel logs for charges of selected groups (+ ML).

    Hits are unique players (latest boost message per speaker). Same script
    linked twice by one player counts once; a later post replaces earlier
    links from that player. ML / ml / Mindlink is tracked per player.

    If file_baseline is provided, only bytes after each file's recorded size
    are considered (session). Brand-new files are counted in full.
    """
    items = charges_for_groups(selected_groups)
    if folder is None:
        text = ""
    else:
        path = Path(folder)
        if not path.is_dir():
            text = ""
        elif file_baseline is not None:
            text = read_logs_delta(path, file_baseline, channels)
        else:
            text = read_logs_combined(path, channels)

    return scan_rows_from_text(text, items)


def baseline_key(item: BoostItem) -> str:
    """Stable key for legacy count-baseline maps (unique per display row)."""
    return item.label


def capture_baseline(
    results: list[ScanRow] | list[tuple[BoostItem, int, str]],
) -> dict[str, int]:
    """Legacy: store raw hit totals as a session baseline keyed by boost label."""
    out: dict[str, int] = {}
    for row in results:
        if isinstance(row, ScanRow):
            out[baseline_key(row.item)] = row.hits
        else:
            item, hits, _ = row
            out[baseline_key(item)] = hits
    return out


def merge_baseline(
    baseline: dict[str, int],
    results: list[ScanRow] | list[tuple[BoostItem, int, str]],
) -> dict[str, int]:
    """Legacy count-baseline merge for newly appearing labels."""
    merged = dict(baseline)
    for row in results:
        if isinstance(row, ScanRow):
            item, hits = row.item, row.hits
        else:
            item, hits, _ = row
        key = baseline_key(item)
        if key not in merged:
            merged[key] = hits
    return merged


def apply_baseline(
    results: list[ScanRow] | list[tuple[BoostItem, int, str]],
    baseline: dict[str, int],
) -> list[ScanRow]:
    """Legacy: convert raw scan totals into session deltas."""
    out: list[ScanRow] = []
    for row in results:
        if isinstance(row, ScanRow):
            item, hits, ml_count, total_links = (
                row.item,
                row.hits,
                row.ml_count,
                row.total_links,
            )
        else:
            item, hits, _ = row
            ml_count = 0
            total_links = 0
        delta = max(0, hits - baseline.get(baseline_key(item), 0))
        out.append(
            ScanRow(
                item=item,
                hits=delta,
                color=status_color(delta),
                ml_count=ml_count if delta > 0 else 0,
                total_links=total_links if delta > 0 else 0,
            )
        )
    return out

