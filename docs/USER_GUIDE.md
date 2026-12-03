# Kanwari FC Helper — User guide / Bedienungsanleitung

---

## English

### What it does

Kanwari FC Helper is a Windows desktop tool for EVE Online fleet commanders. It reads **local** chat logs only (no account login, no cloud upload).

| Feature | Description |
| --- | --- |
| **Boost coverage** | Scans selected EVE boost channels for command-burst charge links and shows traffic-light status (red / yellow / green) per charge type. |
| **Preset channels** | Common boost channels are pre-selected; you can disable them for the session or add custom channel names. |
| **Session baseline** | Only **new** log bytes after start (or after reset) count — old links do not flip the board green. |
| **Mindlink hints** | Detects ML / Mindlink mentions and shows counts next to charges. |
| **Live polling** | Re-reads EVE chat logs about every 2.5 seconds. |
| **Pidgin / Jabber** | Optional Pidgin log folder; watches Delve911 for `System: …` pings to set the fleet target system automatically. |
| **Titan range check** | From fixed start **C-J6MT** (6.0 LY with max skills); green/red frame and distance in LY. Uses public ESI (internet required). |
| **System autocomplete** | Target system field with ESI-backed suggestions (cached under `%LOCALAPPDATA%`). |
| **Settings** | Log folders and channel lists stored in `%LOCALAPPDATA%\Kanwari FC Helper\settings.json`. |

### Install (players, no Python)

1. Open the **GitHub Release** for your version (e.g. `v1.0.0.4`).
2. Download `KanwariFCHelper-vX.X.X.X-win64.zip`.
3. Unzip anywhere (Desktop, Documents, …).
4. Run `KanwariFCHelper.exe`.
5. Set **EVE chat log folder** (usually `%USERPROFILE%\Documents\EVE\logs\Chatlogs`).
6. Optionally set **Pidgin log folder** for Delve911 auto-target.

### Typical FC workflow

1. Start the app before fleet ops (or use **Stand zurücksetzen** when reforming).
2. Confirm boost channels match your fleet comms.
3. Watch **Missing Boosts / Coverage** — aim for green on critical charges (2+ unique boosters).
4. Use **System-Check** or Delve911 pings for move/go decisions within Titan bridge range.

### Developers

Clone the repo, install Python 3.10+, run `run_tests.bat` or `pytest`. See [RELEASE.md](../RELEASE.md) for versioning and publishing.

### Contact / feedback

Questions or improvement ideas: Discord **`cobrakanwari.aac.`**

---

## Deutsch

### Was das Tool kann

Kanwari FC Helper ist ein Windows-Programm für EVE-Online-FCs. Es liest nur **lokale** Chat-Logs (kein Account-Login, kein Cloud-Upload).

| Funktion | Beschreibung |
| --- | --- |
| **Boost-Coverage** | Liest ausgewählte EVE-Boost-Channels und zeigt pro Charge Ampel (rot / gelb / grün). |
| **Preset-Channels** | Übliche Boost-Channels sind vorausgewählt; abwählbar oder eigene Channels ergänzbar. |
| **Session-Baseline** | Nur **neue** Log-Bytes nach Start bzw. nach Reset zählen — alte Links färben nicht grün. |
| **Mindlink** | Erkennt ML / Mindlink und zeigt Zähler an den Charges. |
| **Live-Monitoring** | Scan der EVE-Logs ca. alle 2,5 Sekunden. |
| **Pidgin / Jabber** | Optional Pidgin-Log-Ordner; Delve911 mit `System: …` setzt das Zielsystem automatisch. |
| **Titan-Reichweite** | Start fest **C-J6MT** (6,0 LY); grüner/roter Rahmen und Distanz in LY. Öffentliche ESI (Internet nötig). |
| **System-Vorschläge** | Zielsystem mit ESI-Autocomplete (Cache unter `%LOCALAPPDATA%`). |
| **Einstellungen** | Ordner und Channels in `%LOCALAPPDATA%\Kanwari FC Helper\settings.json`. |

### Installation (Spieler, ohne Python)

1. **GitHub Release** zur Version öffnen (z. B. `v1.0.0.4`).
2. `KanwariFCHelper-vX.X.X.X-win64.zip` laden.
3. Entpacken (Desktop, Dokumente, …).
4. `KanwariFCHelper.exe` starten.
5. **EVE-Log-Ordner** setzen (meist `%USERPROFILE%\Documents\EVE\logs\Chatlogs`).
6. Optional **Pidgin-Log-Ordner** für Delve911-Auto-Ziel.

### Typischer FC-Ablauf

1. App vor der Fleet starten (oder **Stand zurücksetzen** bei Reform).
2. Boost-Channels mit den Fleet-Comms abgleichen.
3. **Missing Boosts / Coverage** beobachten — wichtige Charges grün (2+ verschiedene Booster).
4. **System-Check** oder Delve911-Pings für Moves innerhalb der Titan-Bridgespanne.

### Entwickler

Repo klonen, Python 3.10+, `run_tests.bat` oder `pytest`. Versionierung und Releases: [RELEASE.md](../RELEASE.md).
### Kontakt / Feedback

Fragen oder Verbesserungsvorschläge: Discord **`cobrakanwari.aac.`**
