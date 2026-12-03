# Kanwari FC Helper

Windows desktop helper for EVE Online fleet commanders — boost coverage from chat logs, Delve911 target pings, and Titan range check.

**Owner:** [CobraKanwari](https://github.com/CobraKanwari) · **Current version:** `1.0.0.4` · **Repo:** private (for now)

---

## English

### For players (no Python)

1. Open the latest **GitHub Release**.
2. Download `KanwariFCHelper-vX.X.X.X-win64.zip`.
3. Unzip and run `KanwariFCHelper.exe`.
4. Set your EVE chat log folder (usually `%USERPROFILE%\Documents\EVE\logs\Chatlogs`).

Full feature list and FC workflow: [docs/USER_GUIDE.md](docs/USER_GUIDE.md).

### What it can do

- Traffic-light **command-burst boost coverage** from selected EVE chat channels
- Session baseline so only **new** links count
- Optional **Pidgin / Delve911** auto target (`System: …`)
- **Titan range** check from **C-J6MT** (6.0 LY) via public ESI
- Settings stored only locally under `%LOCALAPPDATA%\Kanwari FC Helper\`

### For developers

```bat
py -3 -m pip install -r requirements-dev.txt
set PYTHONPATH=src
py -3 -m pytest -q
py -3 -m kanwari_fc_helper
```

Versioning, security scan, and release steps: [RELEASE.md](RELEASE.md).

### Contact / feedback

Questions or improvement ideas: Discord **`cobrakanwari.aac.`**

---

## Deutsch

### Für Spieler (ohne Python)

1. Neuestes **GitHub Release** öffnen.
2. `KanwariFCHelper-vX.X.X.X-win64.zip` laden.
3. Entpacken und `KanwariFCHelper.exe` starten.
4. EVE-Chatlog-Ordner setzen (meist `%USERPROFILE%\Documents\EVE\logs\Chatlogs`).

Funktionen und FC-Ablauf: [docs/USER_GUIDE.md](docs/USER_GUIDE.md).

### Was das Tool kann

- Ampel-Anzeige für **Command-Burst-Coverage** aus EVE-Chatlogs
- Session-Baseline: nur **neue** Links zählen
- Optional **Pidgin / Delve911** Auto-Ziel (`System: …`)
- **Titan-Reichweite** ab **C-J6MT** (6,0 LY) über öffentliche ESI
- Einstellungen nur lokal unter `%LOCALAPPDATA%\Kanwari FC Helper\`

### Für Entwickler

Siehe englischen Abschnitt oben bzw. [RELEASE.md](RELEASE.md).

### Kontakt / Feedback

Fragen oder Verbesserungsvorschläge: Discord **`cobrakanwari.aac.`**
