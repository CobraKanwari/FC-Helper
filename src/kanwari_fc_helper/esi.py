"""EVE ESI client for solar-system search and positions (urllib only)."""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .settings import settings_dir
from .systems import SystemPos
from .version import VERSION

ESI_BASE = "https://esi.evetech.net/latest"
USER_AGENT = f"Kanwari-FC-Helper/{VERSION} (desktop; local use)"
REQUEST_TIMEOUT_S = 20
NAMES_BATCH = 1000
CACHE_FILE_NAME = "esi_systems_cache.json"
# Single resolve() writes can leave a tiny names map — not enough for autocomplete.
MIN_NAME_INDEX = 100


class EsiError(Exception):
    """Base ESI / network error with a German user message."""


class EsiOfflineError(EsiError):
    """No network / ESI unreachable."""


def _cache_path() -> Path:
    return settings_dir() / CACHE_FILE_NAME


def _load_cache() -> dict[str, Any]:
    path = _cache_path()
    if not path.is_file():
        return {"names": {}, "positions": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeError):
        return {"names": {}, "positions": {}}
    if not isinstance(data, dict):
        return {"names": {}, "positions": {}}
    names = data.get("names")
    positions = data.get("positions")
    if not isinstance(names, dict):
        names = {}
    if not isinstance(positions, dict):
        positions = {}
    return {"names": names, "positions": positions}


def _save_cache(data: dict[str, Any]) -> None:
    path = _cache_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _request(
    method: str,
    path: str,
    body: Any | None = None,
) -> Any:
    url = f"{ESI_BASE}{path}"
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    data: bytes | None = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_S) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        raise EsiError(
            f"ESI-Fehler ({exc.code}). Bitte später erneut versuchen."
        ) from exc
    except (urllib.error.URLError, TimeoutError, socket.timeout, OSError) as exc:
        raise EsiOfflineError(
            "Keine Verbindung zu ESI. Bitte Online-Verbindung prüfen."
        ) from exc
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise EsiError("Ungültige Antwort von ESI.") from exc


def ensure_name_index(*, force: bool = False) -> dict[str, int]:
    """
    Ensure LocalAppData cache has id→name for all solar systems.

    Returns mapping name → system_id (case-preserving keys; lookup via casefold).
    """
    cache = _load_cache()
    names: dict[str, Any] = cache.get("names") or {}
    if not force and len(names) >= MIN_NAME_INDEX:
        return {str(k): int(v) for k, v in names.items()}

    system_ids = _request("GET", "/universe/systems/")
    if not isinstance(system_ids, list) or not system_ids:
        raise EsiError("ESI lieferte keine Sonnensysteme.")

    resolved: dict[str, int] = {}
    for i in range(0, len(system_ids), NAMES_BATCH):
        batch = [int(x) for x in system_ids[i : i + NAMES_BATCH]]
        entries = _request("POST", "/universe/names/", batch)
        if not isinstance(entries, list):
            raise EsiError("ESI-Namensauflösung fehlgeschlagen.")
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            # ESI returns category "solar_system" for these IDs.
            if entry.get("category") != "solar_system":
                continue
            sid = entry.get("id")
            name = entry.get("name")
            if sid is None or not name:
                continue
            resolved[str(name)] = int(sid)

    cache["names"] = resolved
    _save_cache(cache)
    return resolved


def _name_index() -> dict[str, int]:
    """Cached names if present; otherwise empty (caller may sync)."""
    cache = _load_cache()
    names = cache.get("names") or {}
    return {str(k): int(v) for k, v in names.items()}


def name_index_ready(min_names: int = MIN_NAME_INDEX) -> bool:
    """True when LocalAppData cache has enough solar system names for autocomplete."""
    return len(_name_index()) >= max(1, int(min_names))


def search_systems(query: str, limit: int = 25) -> list[tuple[int, str]]:
    """
    Prefix search over cached solar system names (autocomplete).

    Syncs the name index from ESI on first use. Offline → EsiOfflineError.
    """
    q = (query or "").strip()
    if len(q) < 1:
        return []

    names = _name_index()
    # Partial caches (e.g. single resolve) are not enough for autocomplete.
    if len(names) < MIN_NAME_INDEX:
        names = ensure_name_index(force=True)

    folded = q.casefold()
    starts: list[tuple[int, str]] = []
    contains: list[tuple[int, str]] = []
    for name, sid in names.items():
        nf = name.casefold()
        if nf.startswith(folded):
            starts.append((sid, name))
        elif folded in nf:
            contains.append((sid, name))
    starts.sort(key=lambda t: t[1].casefold())
    contains.sort(key=lambda t: t[1].casefold())
    merged = starts + [x for x in contains if x not in starts]
    return merged[: max(1, int(limit))]


def resolve_system_by_name(name: str) -> SystemPos:
    """Resolve a system name to SystemPos (cache + ESI)."""
    clean = (name or "").strip()
    if not clean:
        raise EsiError("Bitte einen Systemnamen eingeben.")

    names = _name_index()
    sid: int | None = None
    canonical = clean
    if names:
        for n, i in names.items():
            if n.casefold() == clean.casefold():
                sid = i
                canonical = n
                break
    if sid is None:
        # Exact ESI lookup without waiting for full index
        payload = _request("POST", "/universe/ids/", [clean])
        systems = (payload or {}).get("systems") if isinstance(payload, dict) else None
        if isinstance(systems, list) and systems:
            hit = systems[0]
            sid = int(hit["id"])
            canonical = str(hit.get("name") or clean)
        else:
            # Try ensuring index then match again
            names = ensure_name_index()
            for n, i in names.items():
                if n.casefold() == clean.casefold():
                    sid = i
                    canonical = n
                    break
    if sid is None:
        raise EsiError(f'System „{clean}“ nicht gefunden.')

    return get_system(sid, preferred_name=canonical)


def get_system(system_id: int, preferred_name: str | None = None) -> SystemPos:
    """Fetch (or load cached) position for a solar system id."""
    cache = _load_cache()
    positions: dict[str, Any] = cache.setdefault("positions", {})
    key = str(int(system_id))
    hit = positions.get(key)
    if isinstance(hit, dict) and all(k in hit for k in ("x", "y", "z", "name")):
        return SystemPos(
            system_id=int(system_id),
            name=str(hit["name"]),
            x=float(hit["x"]),
            y=float(hit["y"]),
            z=float(hit["z"]),
        )

    data = _request("GET", f"/universe/systems/{int(system_id)}/")
    if not isinstance(data, dict):
        raise EsiError(f"System-ID {system_id} nicht geladen.")
    pos = data.get("position") or {}
    try:
        x, y, z = float(pos["x"]), float(pos["y"]), float(pos["z"])
    except (KeyError, TypeError, ValueError) as exc:
        raise EsiError(f"Keine Position für System-ID {system_id}.") from exc
    name = preferred_name or str(data.get("name") or key)
    positions[key] = {"name": name, "x": x, "y": y, "z": z}
    # Keep names map warm
    names = cache.setdefault("names", {})
    if isinstance(names, dict):
        names[name] = int(system_id)
    _save_cache(cache)
    return SystemPos(system_id=int(system_id), name=name, x=x, y=y, z=z)


def clear_cache_for_tests() -> None:
    """Test helper: remove ESI cache file if present."""
    path = _cache_path()
    try:
        if path.is_file():
            path.unlink()
    except OSError:
        pass
