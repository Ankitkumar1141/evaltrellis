"""Fail on audit errors and vulnerabilities, with one conditional advisory warning."""

import json
import subprocess
import sys
from pathlib import Path

import reportlab


def warning_only(package: dict, advisory: dict) -> bool:
    # ReportLab requires Pillow. Neither the app nor the installed PDF library
    # uses ImageMath. Recheck this on every run and block once a fix is published.
    if (
        package["name"].lower() != "pillow"
        or package["version"] != "13.0.0"
        or advisory["id"] not in {"CVE-2026-137940", "GHSA-rr9w-vmjp-9cg9"}
        or advisory["fix_versions"] != []
    ):
        return False
    roots = (Path("evaltrellis"), Path(reportlab.__file__).parent)
    return all(
        b"imagemath" not in file.read_bytes().lower()
        for root in roots
        for file in root.rglob("*.py")
    )


def main() -> int:
    audit = subprocess.run(
        [
            sys.executable,
            "-m",
            "pip_audit",
            "-r",
            "requirements.txt",
            "--no-deps",
            "--disable-pip",
            "--strict",
            "--format",
            "json",
        ],
        stdout=subprocess.PIPE,
        check=False,
    )
    if audit.returncode not in (0, 1):
        return audit.returncode
    packages = json.loads(audit.stdout)["dependencies"]
    if not packages or any("skip_reason" in package for package in packages):
        raise SystemExit("Incomplete dependency audit")
    findings = [(p, v) for p in packages for v in p["vulns"]]
    if not findings:
        return audit.returncode
    blocked = False
    for package, advisory in findings:
        label = f"{package['name']} {package['version']} {advisory['id']}"
        if warning_only(package, advisory):
            print(f"::warning::{label} - no published fix. ImageMath is unused. See SECURITY.md.")
        else:
            print(f"::error::{label} fixes: {advisory['fix_versions']}")
            blocked = True
    return int(blocked)


if __name__ == "__main__":
    sys.exit(main())
