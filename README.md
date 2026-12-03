# Kanwari FC Helper

Desktop-Tool für EVE Online Fleet Commander (Guido Heinzen). Scannt Chat-Logs ausgewählter Boost-Channels auf Command-Burst-Charges und zeigt Coverage als Ampel (rot / gelb / grün).

## Installationspfad (Windows)

**Zielort auf dem NAS / Rechner:**

```text
C:\NAS\Coding\Kanwari FC Helper\
```

Den kompletten Projektordner dorthin kopieren oder syncen.

## App starten (Doppelklick)

Im Ordner `C:\NAS\Coding\Kanwari FC Helper\` doppelklicken:

| Datei | Zweck |
| --- | --- |
| **`Start.bat`** | **Empfohlen** — startet `KanwariFCHelper.exe` → **FC-Icon in der Taskleiste** (nicht Python) |
| **`Kanwari FC Helper.lnk`** | Verknüpfung mit FC-Icon |
| `Start.vbs` | Start ohne CMD-Fenster (ebenfalls gestempelter Launcher) |
| `run_app.bat` | Start mit sichtbarer Konsole (nur zum Debuggen) |
| `run_tests.bat` | Tests ausführen |

Taskleisten-Icon: `tools\runtime\KanwariFCHelper.exe` + `bootstrap.pyw` (pin-sicher). Neu bauen: `powershell -File scripts\build_taskbar_launcher.ps1` und `powershell -File scripts\create_start_shortcut.ps1`.

**An Taskleiste anheften:** alten Pin lösen → **Start.bat** einmal starten → Verknüpfung **`Kanwari FC Helper.lnk`** anheften (oder laufende App erneut anheften). Der Launcher braucht **keine** Argumente mehr und startet auch vom Pin.

Beim Doppelklick auf **`Start.bat`** erscheint kurz ein schwarzes Fenster — danach das Programm mit dem FC-Symbol unten in der Taskleiste.

Einstellungen (EVE-Log-Ordner, Pidgin-Log-Ordner, Channels) liegen in `%LOCALAPPDATA%\Kanwari FC Helper\settings.json`.

## Voraussetzungen

- Windows 10/11
- [Python 3.10+](https://www.python.org/downloads/) (bei Installation „Add python.exe to PATH“ aktivieren) **oder** der `py`-Launcher
- `tkinter` ist bei der offiziellen Windows-Python-Installation enthalten

## App starten (manuell)

```bat
cd /d "C:\NAS\Coding\Kanwari FC Helper"
set PYTHONPATH=C:\NAS\Coding\Kanwari FC Helper\src
py -3 -m kanwari_fc_helper
```

## Tests

```bat
cd /d "C:\NAS\Coding\Kanwari FC Helper"
py -3 -m pip install -r requirements-dev.txt
set PYTHONPATH=C:\NAS\Coding\Kanwari FC Helper\src
py -3 -m pytest -q
```

Oder: `run_tests.bat`

## Bedienung

1. **Eve Log Ordner** — typisch  
   `%USERPROFILE%\Documents\EVE\logs\Chatlogs`
2. **Pidgin-Log-Ordner wählen…** — typisch  
   `%APPDATA%\.purple\logs\jabber\<account>\delve911@conference.goonfleet.com.chat`  
   (oder der Jabber-Elternordner; Delve911 wird erkannt). Beim Programmstart bleibt das Zielsystem leer; schon im Log stehende Pings werden nicht geprüft. Neue Delve911-Pings mit **`System: …`** (z. B. `System: SHBF-V`) setzen sofort das Zielsystem und starten denselben Titan-Check wie **Prüfen** (Start immer **C-J6MT**, Skills 5 → **6,0 LY**; grün/rot Rahmen). Formup wird ignoriert (immer C-J).
3. Unter **Boost Channels** sind beim Start alle Presets angehakt (abwählbar für die Session). Es werden nur Log-Dateien der angehakten Channel-Namen gelesen (`ChannelName_YYYYMMDD_HHMMSS_CharID.txt`, UTF-16).
4. Unter **Eigene Channels** weitere Channel-Namen eintragen (Haken = scannen, 🗑 = löschen).
5. In **Missing Boosts / Coverage** steht bei jeder Gruppe (Armor/Shield/Info/Skirmish) ein Haken am Gruppentitel. Beim Start sind **alle vier** angehakt; abwählen stoppt Scan/Anzeige für die Session (nicht über Restarts persistiert).
6. Beim Start (und nach Ordnerwechsel) wird pro Log-Datei die **Byte-Größe** als Session-Baseline gespeichert. Angezeigt werden nur Treffer in **neu angehängten Bytes** bzw. in brandneuen Dateien (historische Links starten bei 0 / rot). Pidgin-HTML-Zeilen ebenso: nur **neue** Zeilen nach Session-Start.
7. Die App **pollt automatisch alle ~2,5 s** EVE- und Pidgin-Logs (Monitoring aktiv in der Statusleiste).
8. **Stand zurücksetzen** setzt die Dateigrößen-Baseline neu — alle Anzeigen gehen wieder auf 0 (rot); nur danach neu auftauchende Links zählen. Gleichzeitig werden Zielsystem, Reichweiten-Rahmen und die Delve911-Systemzeile geleert. Ein neuer Ping füllt das Ziel wieder.
9. Farben je Charge = eindeutige Spieler (letzte Boost-Nachricht zählt; gleiches Script 2× vom selben Spieler = 1):
   - **Rot** — 0 Spieler
   - **Gelb** — genau 1 Spieler
   - **Grün** — 2+ Spieler
   Hinter jedem Link steht zusätzlich **`gesamt N`** = wie oft dieser Charge im Channel (Session) gelinkt wurde (alle Posts, auch wenn Coverage nur einmal zählt).
10. Neue Links eines Spielers ersetzen seine vorherigen. **ML** / **ml** / **Mindlink** erscheint hinter den Charges als `(N ML)` (kein eigener Mindlink-Kasten).
11. **System-Check** (neben Boost Channels): Startsystem fest **C-J6MT** (Skills 5 → **6,0 LY**). Zielsystem tippen — die Vorschlagsliste filtert mit (Fokus bleibt im Feld, weiter tippen möglich). **Enter** übernimmt den markierten Vorschlag, **Prüfen** startet den Check. Dicker grüner Rahmen = in Reichweite, dicker blinkender roter Rahmen = außerhalb; Distanz in LY (DE-Format). Keine manuelle Systemliste; Offline → klare Fehlermeldung.

Version steht oben im Fenster (aktuell `v1.0.0.4`).

## GitHub (Releases & EXE)

Spieler ohne Python: auf **GitHub Releases** die ZIP **`KanwariFCHelper-v<version>-win64.zip`** laden, entpacken, `KanwariFCHelper.exe` starten.

- Anleitung (Deutsch + Englisch): [docs/USER_GUIDE.md](docs/USER_GUIDE.md)
- Release-Prozess & Sicherheits-Scan: [RELEASE.md](RELEASE.md)
- Patchnotes: [docs/releases/](docs/releases/)



## Projektstruktur

```text
C:\NAS\Coding\Kanwari FC Helper\
  README.md
  Start.bat
  Start.vbs
  pyproject.toml
  run_app.bat
  run_tests.bat
  requirements-dev.txt
  sample_logs\
  scripts\
  src\kanwari_fc_helper\
  tests\
```

## Versionierung

Vierstellige Version `A.B.C.D` (aktuell `1.0.0.4`). Letzte Ziffer +1 pro Release; bei 9 Übertrag nach links (`1.0.0.9` → `1.0.1.0`). Details: [RELEASE.md](RELEASE.md).
