# Release process / Release-Prozess

Owner account: **CobraKanwari** (not AAC / code.gnf.lt).

---

## English

### Version scheme (`A.B.C.D`)

- Start: `1.0.0.4`
- Each release: increment the **last** digit by 1
- When a digit is **9**: set that digit to **1** and increment the digit to its left  
  Examples: `1.0.0.9` → `1.0.1.1` · `1.0.9.9` → `1.1.1.1`

Update **both**:

- `src/kanwari_fc_helper/version.py` → `VERSION = "…"`
- `pyproject.toml` → `version = "…"`

### Patch notes (required, bilingual)

Before tagging, add `docs/releases/<version>.md` with:

1. **English** section (from previous version → new version)
2. **Deutsch** section (same)

Use `scripts/prepare_release_notes.py` to scaffold the file.

### Security before every upload

```bat
py -3 scripts\security_scan_before_upload.py
py -3 -m pytest -q -m "not integration"
```

If the security scan fails: **do not push**.

### Publish a release (builds EXE on GitHub)

```bat
git add -A
git commit -m "Release vX.X.X.X"
git tag vX.X.X.X
git push origin main
git push origin vX.X.X.X
```

Tag push runs `.github/workflows/release.yml`: security scan → tests → PyInstaller ZIP → GitHub Release asset.

---

## Deutsch

### Versionschema (`A.B.C.D`)

- Start: `1.0.0.4`
- Jedes Release: letzte Ziffer **+1**
- Bei **9**: Ziffer auf **1**, linke Ziffer +1  
  Beispiele: `1.0.0.9` → `1.0.1.1` · `1.0.9.9` → `1.1.1.1`

### Patchnotes (Pflicht, zweisprachig)

Vor dem Tag: `docs/releases/<version>.md` mit **English** und **Deutsch**.

### Sicherheit vor jedem Upload

Sicherheits-Scan und Tests müssen grün sein — sonst kein Push.

### Release veröffentlichen

Tag `vX.X.X.X` pushen → GitHub baut die Windows-EXE/ZIP automatisch und hängt sie an das Release.
