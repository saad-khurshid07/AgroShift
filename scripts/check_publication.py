"""Check Git publication candidates without printing credential values.

This is a narrow preflight, not a substitute for reviewing the staged diff.
Uses only the standard library and never transmits files or secret values.
"""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
git = ["git", "-c", f"safe.directory={ROOT.as_posix()}"]
listed = subprocess.check_output(
    git + ["ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT
)
paths = sorted(set(p.decode("utf-8") for p in listed.split(b"\0") if p))
patterns = {
    "Google API credential": rb"(?:AIza|AQ\.)[A-Za-z0-9_-]{30,}",
    "GitHub credential": rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})",
    "private key": rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "database URL with password": rb"postgres(?:ql)?://[^\s/:]+:[^\s@]+@",
}
secrets = []
env = ROOT / "backend" / ".env"
if env.exists():
    for line in env.read_text(encoding="utf-8-sig").splitlines():
        key, sep, value = line.partition("=")
        value = value.strip().strip("\"'")
        if sep and re.search(r"(?:KEY|TOKEN|SECRET|PASSWORD)$", key.strip()) and len(value) >= 12:
            secrets.append(value.encode())
failures = []
total = 0
for name in paths:
    path = ROOT / name
    if not path.is_file():
        continue
    payload = path.read_bytes()
    total += len(payload)
    if path.name.startswith(".env") and path.name != ".env.example":
        failures.append((name, "private environment file"))
    if len(payload) >= 100 * 1024 * 1024:
        failures.append((name, "file at or above GitHub's 100 MiB limit"))
    for label, pattern in patterns.items():
        if re.search(pattern, payload):
            failures.append((name, label))
    if any(secret in payload for secret in secrets):
        failures.append((name, "matches a configured local secret"))
print(f"Checked {len(paths)} publication candidates ({total / 1024 / 1024:.1f} MiB).")
for name, label in failures:
    print(f"REVIEW: {name}: {label}")
if not failures:
    print("No matching credentials, private environment files or oversized files found.")
sys.exit(bool(failures))
