# Release workflow — Kanwari FC Helper

Documentation is bilingual where it matters: each release has **English and German** sections in `docs/releases/<version>.md`.

## Version format

Four digits: `A.B.C.D` (each part 0–9).

- Bump the **last** digit by 1 for each release.
- When a digit would become 10, set it to **0** and add 1 to the previous digit (e.g. `1.0.0.9` → `1.0.1.0`).

Update **both**:

- `src/kanwari_fc_helper/version.py` → `VERSION`
- `pyproject.toml` → `version`

Helper (optional):

```bat
py -3 -c "from kanwari_fc_helper.version import VERSION, bump_version; print(bump_version(VERSION))"
```

Run from project root with `PYTHONPATH=src`.

## Before every push or release

```bat
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\pre_push_verify.ps1
```

This runs:

1. `python scripts/security_scan_before_upload.py` — **fails** on tokens, private keys, `.env`, forbidden local paths.
2. `pytest -q -m "not integration"` — unit tests.

Do **not** push if the security scan fails.

## Preparing a new release

1. Implement changes and bump `VERSION` / `pyproject.toml`.
2. Create notes:  
   `py -3 scripts/prepare_release_notes.py 1.0.0.5 --previous 1.0.0.4`  
   Fill in **English** and **Deutsch** sections.
3. Run `scripts\pre_push_verify.ps1`.
4. Commit and push `main`.
5. Tag (must match `VERSION`):

   ```bat
   git tag v1.0.0.4
   git push origin main
   git push origin v1.0.0.4
   ```

6. GitHub Actions workflow **Release** builds `KanwariFCHelper.exe` with PyInstaller, zips `KanwariFCHelper-v<version>-win64.zip`, and attaches it to the GitHub Release. Release body = `docs/releases/<version>.md`.

## What must never be committed

- API tokens, passwords, private keys, `.env` with secrets
- `tools/runtime/*.exe`, `*.dll`, `python_home.txt`
- Machine-specific credentials or personal log dumps with real account data

## GitHub repo setup (maintainer)

```bat
gh auth login
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\pre_push_verify.ps1
git push -u origin main
git push origin v1.0.0.4
```

If the repo is private, only collaborators see source; Releases are still downloadable for those with access.

---

## Versionierung (Kurz, Deutsch)

- Vierstellig `A.B.C.D`, letzte Ziffer +1, Übertrag bei 9.
- Vor jedem Push: `scripts\pre_push_verify.ps1` (Sicherheit + Tests).
- Release-Notizen in `docs/releases/<version>.md` **EN + DE**.
- Tag `v<version>` pushen → GitHub baut die EXE automatisch.