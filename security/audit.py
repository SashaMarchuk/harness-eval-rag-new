"""Audit the locked dependencies for the current Python and platform."""

import json
import subprocess
import sys
import tomllib
from datetime import UTC, date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

POLICY = Path(__file__).with_name("audit-ignore.toml")


def today():
    return datetime.now(UTC).date()


def text(value):
    return isinstance(value, str) and bool(value.strip())


def exceptions():
    records = tomllib.loads(POLICY.read_text(encoding="utf-8"))["ignore"]
    if not isinstance(records, list):
        raise TypeError("Expected an ignore array")
    ignored = set()
    current = today()
    for entry in records:
        if not isinstance(entry, dict) or not text(entry.get("id")):
            raise ValueError("Missing ignore ID")
        identifier = entry["id"]
        if identifier in ignored:
            raise ValueError(f"Duplicate ignore: {identifier}")
        if not text(entry.get("reason")) or type(entry.get("expires")) is not date:
            raise ValueError(f"Invalid reason or expiry: {identifier}")
        if entry["expires"] < current:
            raise ValueError(f"Expired ignore: {identifier}")
        ignored.add(identifier)
    return ignored


def scan():
    with TemporaryDirectory() as directory:
        requirements = Path(directory) / "requirements.txt"
        subprocess.run(
            [
                "uv",
                "export",
                "--locked",
                "--all-extras",
                "--all-groups",
                "--no-emit-project",
                "--no-hashes",
                "--format",
                "requirements.txt",
                "--output-file",
                str(requirements),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        expected = {}
        lines = requirements.read_text(encoding="utf-8").splitlines()
        for index, line in enumerate(lines):
            if line.strip() and not line.lstrip().startswith("#"):
                pin = Requirement(line)
                specifier, = pin.specifier
                if specifier.operator != "==":
                    raise ValueError(f"Expected exact pin: {pin.name}")
                version = Version(specifier.version)
                if version.local is not None:
                    lines[index] = line.replace(specifier.version, version.public, 1)
                if pin.marker is None or pin.marker.evaluate():
                    expected[canonicalize_name(pin.name)] = Version(version.public)
                    if version.local is not None:
                        print(f"{pin.name} {version} (lookup {version.public})")
        requirements.write_text("\n".join(lines) + "\n", encoding="utf-8")
        result = subprocess.run(
            ["pip-audit", "--no-deps", "--disable-pip", "--format", "json", "-r", str(requirements)],
            check=False,
            stdout=subprocess.PIPE,
            text=True,
        )
    if result.returncode not in (0, 1):
        raise ValueError(f"pip-audit exited with {result.returncode}")
    report = json.loads(result.stdout)
    dependencies = report["dependencies"]
    if not isinstance(dependencies, list) or not dependencies:
        raise ValueError("Empty or invalid dependency report")
    for dep in dependencies:
        if "skip_reason" in dep:
            raise ValueError(f"Skipped {dep['name']}: {dep['skip_reason']}")
        name = canonicalize_name(dep["name"])
        if name not in expected or Version(dep["version"]) != expected.pop(name):
            raise ValueError(f"Unexpected package or version: {name}")
    if expected:
        raise ValueError(f"Missing packages: {', '.join(sorted(expected))}")
    if any(dep["vulns"] for dep in dependencies) != bool(result.returncode):
        raise ValueError("pip-audit status disagrees with findings")
    return report


def evaluate(report, ignored):
    dependencies = report["dependencies"]
    findings = []
    for dep in dependencies:
        if not text(dep["name"]) or not text(dep["version"]) or not isinstance(dep["vulns"], list):
            raise ValueError("Invalid dependency record")
        for vuln in dep["vulns"]:
            fixes = vuln["fix_versions"]
            if not text(vuln["id"]) or not isinstance(fixes, list) or not all(map(text, fixes)):
                raise ValueError("Invalid vulnerability record")
            findings.append((dep["name"], vuln["id"], fixes))

    blocked = 0
    for name, identifier, fixes in findings:
        if not fixes:
            status = "no fix available"
        elif identifier in ignored:
            status = "ignored"
        else:
            status = f"fix available: {', '.join(fixes)}"
            blocked += 1
        print(f"{name} {identifier} {status}")
    print(f"Scanned {len(dependencies)} packages, {len(findings)} findings, {blocked} blocking.")
    return int(blocked > 0)


def main():
    try:
        ignored = exceptions()
        return evaluate(scan(), ignored)
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as error:
        print(f"Audit failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
