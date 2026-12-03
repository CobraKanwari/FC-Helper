"""Fail if tracked project files look like they contain secrets or local-only paths."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Paths never scanned (even if present locally).
SKIP_RELATIVE_PREFIXES = (
    ".git/",
    ".venv/",
    "venv/",
    "dist/",
    "build/",
    "__pycache__/",
    ".pytest_cache/",
    "tools/runtime/",
)

SKIP_BASENAMES = frozenset(
    {
        "security_scan_before_upload.py",
        "prepare_release_notes.py",
    }
)

# Committed only in excluded runtime; still block if someone force-adds it.
FORBIDDEN_BASENAMES = frozenset(
    {
        "python_home.txt",
        ".env",
    }
)

PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"), "GitHub personal access token"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "GitHub fine-grained PAT"),
    (re.compile(r"\bgho_[A-Za-z0-9]{20,}\b"), "GitHub OAuth token"),
    (re.compile(r"\bghu_[A-Za-z0-9]{20,}\b"), "GitHub user token"),
    (re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"), "API secret key (sk-)"),
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"), "Private key block"),
    (re.compile(r"\baws_secret_access_key\s*=\s*['\"][^'\"]+['\"]", re.I), "AWS secret"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AWS access key id"),
    (
        re.compile(
            r"(?i)(?:api[_-]?key|client[_-]?secret|access[_-]?token)\s*[:=]\s*['\"][^'\"]{8,}['\"]"
        ),
        "Hard-coded API key / token",
    ),
    (re.compile(r"\bpassword\s*[:=]\s*['\"][^'\"]{4,}['\"]", re.I), "Hard-coded password"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"), "Slack token"),
]

# Allow obvious non-secrets (User-Agent, test doubles, regex token names).
ALLOW_LINE_SUBSTRINGS = (
    "USER_AGENT",
    "ML_TOKEN_RE",
    "_BLOCKED_SYSTEM_TOKENS",
    "test_ml_token",
    "GitHub personal access token",
    "Populate the GH_TOKEN",
)


def _should_skip(rel_posix: str) -> bool:
    if any(rel_posix.startswith(p) for p in SKIP_RELATIVE_PREFIXES):
        return True
    name = Path(rel_posix).name
    return name in SKIP_BASENAMES


def iter_scan_files() -> list[Path]:
    files: list[Path] = []
    try:
        out = subprocess.check_output(
            ["git", "ls-files", "-z"],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
        )
        raw = [p for p in out.split(b"\0") if p]
        for b in raw:
            rel = b.decode("utf-8", errors="replace")
            if _should_skip(rel.replace("\\", "/")):
                continue
            files.append(ROOT / rel)
    except (subprocess.CalledProcessError, FileNotFoundError):
        for path in ROOT.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(ROOT).as_posix()
            if _should_skip(rel):
                continue
            files.append(path)
    return sorted(set(files))


def scan_file(path: Path) -> list[str]:
    rel = path.relative_to(ROOT).as_posix()
    if Path(rel).name in FORBIDDEN_BASENAMES:
        return [f"{rel}: forbidden filename (local machine metadata)"]
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return [f"{rel}: cannot read ({exc})"]
    # Local profile paths in docs are ok; block under tools/ or committed settings.
    if re.search(r"C:\\Users\\[^\\]+\\", text) and rel.startswith("tools/"):
        return [f"{rel}: contains a Windows user profile path"]
    issues: list[str] = []
    for i, line in enumerate(text.splitlines(), start=1):
        if any(sub in line for sub in ALLOW_LINE_SUBSTRINGS):
            continue
        for pat, label in PATTERNS:
            if pat.search(line):
                issues.append(f"{rel}:{i}: possible {label}")
                break
    return issues


def main() -> int:
    issues: list[str] = []
    for path in iter_scan_files():
        issues.extend(scan_file(path))
    if issues:
        print("SECURITY SCAN FAILED — do not push:", file=sys.stderr)
        for item in issues:
            print(f"  - {item}", file=sys.stderr)
        return 1
    print(f"Security scan OK ({len(iter_scan_files())} files).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())