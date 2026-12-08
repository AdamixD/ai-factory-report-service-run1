"""Licence gate (ai-factory-core ADR-0024): every installed package carries an allowed licence.

Runtime dependencies (the closure of `[project] dependencies`) only permissive licences;
development tools may also be MPL-2.0, CC-BY-4.0 or Python-2.0. A missing or any other
licence fails. Exceptions (ADR-0024) are reviewed by hand and listed in EXCEPTIONS per
`name==version` with the licence and evidence, so an upgrade is reviewed again.
Legal approval stays with each organisation's policy.

Usage: uv run python -m scripts.check_licenses   (exit 0 = ok, 1 = a licence is not allowed)
"""

from __future__ import annotations

import re
import sys
import tomllib
from collections.abc import Iterable
from importlib import metadata
from pathlib import Path

PERMISSIVE = {
    "MIT",
    "MIT-0",
    "Apache-2.0",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "ISC",
    "0BSD",
    "CC0-1.0",
    "BlueOak-1.0.0",
    "Unlicense",
    "PSF-2.0",
}
DEV_ONLY = {"MPL-2.0", "CC-BY-4.0", "Python-2.0"}
# Trove classifiers and free-text licence fields of older metadata, mapped to SPDX.
CLASSIFIERS = {
    "License :: OSI Approved :: MIT License": "MIT",
    "License :: OSI Approved :: Apache Software License": "Apache-2.0",
    "License :: OSI Approved :: BSD License": "BSD-3-Clause",
    "License :: OSI Approved :: ISC License (ISCL)": "ISC",
    "License :: OSI Approved :: Python Software Foundation License": "PSF-2.0",
    "License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)": "MPL-2.0",
    "License :: OSI Approved :: The Unlicense (Unlicense)": "Unlicense",
}
TEXT = {
    "mit": "MIT",
    "mit license": "MIT",
    "the mit license": "MIT",
    "apache 2.0": "Apache-2.0",
    "apache-2.0": "Apache-2.0",
    "apache license 2.0": "Apache-2.0",
    "apache software license": "Apache-2.0",
    "bsd": "BSD-3-Clause",
    "bsd license": "BSD-3-Clause",
    "bsd-3-clause": "BSD-3-Clause",
    "bsd 3-clause license": "BSD-3-Clause",
    "bsd 2-clause license": "BSD-2-Clause",
    "bsd-2-clause": "BSD-2-Clause",
    "3-clause bsd license": "BSD-3-Clause",
    "new bsd license": "BSD-3-Clause",
    "isc": "ISC",
    "isc license": "ISC",
    "mpl-2.0": "MPL-2.0",
    "mozilla public license 2.0 (mpl 2.0)": "MPL-2.0",
    "psf-2.0": "PSF-2.0",
}
# Reviewed by hand: {"name==version": ("SPDX", "reason and evidence")}; accepted as listed.
EXCEPTIONS: dict[str, tuple[str, str]] = {
    "certifi==2026.11.20": (
        "MPL-2.0",
        "Mozilla's CA bundle, required by requests of the OTLP exporter and used unmodified; MPL-2.0 is "
        "file-level copyleft "
        "(https://github.com/certifi/python-certifi/blob/master/LICENSE)",
    ),
    "pillow==13.0.0": (
        "MIT-CMU",
        "Image library required by WeasyPrint (ADR-0001); MIT-CMU is an OSI-approved permissive licence "
        "of the HPND family (https://github.com/python-pillow/Pillow/blob/13.0.0/LICENSE, "
        "https://spdx.org/licenses/MIT-CMU.html); accepted by the PO/maintainer proxy (coordinator, "
        "2026-12-08); approval for a given organisation stays with its legal policy (ADR-0024)",
    ),
    "pyphen==0.19.0": (
        "MPL-1.1",
        "Hyphenation, a hard dependency of WeasyPrint (ADR-0001); tri-licensed GPL-2.0-or-later OR "
        "LGPL-2.1-or-later OR MPL-1.1 (package metadata License-Expression; "
        "https://github.com/Kozea/Pyphen/blob/0.19.0/LICENSE), taken under MPL-1.1, file-level copyleft; "
        "used unmodified and not redistributed in modified form; accepted by the PO/maintainer proxy "
        "(coordinator, 2026-12-08); approval for a given organisation stays with its legal policy (ADR-0024)",
    ),
}

API = Path(__file__).resolve().parents[1]


def canonical(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def requirement_name(requirement: str) -> str:
    return canonical(re.split(r"[\s;<>=!~\[(]", requirement, maxsplit=1)[0])


def runtime_closure() -> set[str]:
    with (API / "pyproject.toml").open("rb") as handle:
        roots = tomllib.load(handle)["project"]["dependencies"]
    seen: set[str] = set()
    todo = [requirement_name(r) for r in roots]
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        try:
            requires = metadata.requires(name) or []
        except metadata.PackageNotFoundError:
            continue
        todo.extend(requirement_name(r) for r in requires if "extra ==" not in r)
    return seen


def licence_of(dist: metadata.Distribution) -> str | None:
    meta = dist.metadata
    if expression := meta.get("License-Expression"):
        return str(expression)
    text = (meta.get("License") or "").strip()
    if text and "\n" not in text and text.lower() in TEXT:
        return TEXT[text.lower()]
    found = sorted({CLASSIFIERS[c] for c in meta.get_all("Classifier") or [] if c in CLASSIFIERS})
    return " OR ".join(found) if found else None


def allowed(expression: str, dev: bool) -> bool:
    """SPDX: `A OR B` passes when one side passes; `A AND B` needs both."""
    text = expression.replace("(", " ").replace(")", " ").strip()
    if re.search(r"\sAND\s", text):
        return all(allowed(part, dev) for part in re.split(r"\s+AND\s+", text))
    return any(item in PERMISSIVE or (dev and item in DEV_ONLY) for item in re.split(r"\s+OR\s+", text))


def problems(distributions: Iterable[metadata.Distribution], runtime: set[str]) -> list[str]:
    """One message per installed package whose licence is missing or not allowed."""
    found = []
    for dist in sorted(distributions, key=lambda d: canonical(d.name)):
        name = canonical(dist.name)
        if name == "api" or f"{dist.name}=={dist.version}" in EXCEPTIONS:
            continue
        dev = name not in runtime
        expression = licence_of(dist)
        role = "development" if dev else "runtime"
        if expression is None:
            found.append(
                f"{dist.name}=={dist.version} ({role}): no licence in its metadata; review it and add it to EXCEPTIONS"
            )
        elif not allowed(expression, dev):
            found.append(
                f"{dist.name}=={dist.version} ({role}): licence {expression!r} is not allowed (ADR-0024)"
            )
    return found


def main() -> int:
    runtime = runtime_closure()
    found = problems(metadata.distributions(), runtime)
    for problem in found:
        print(f"error: {problem}", file=sys.stderr)
    if not found:
        print(f"licences: ok ({len(runtime)} runtime packages)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
