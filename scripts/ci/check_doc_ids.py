#!/usr/bin/env python3
"""Document ID checks (ai-factory-core ADR-0007).

- ADR files are named ADR-NNNN-kebab.md, numbers are unique, frontmatter has a status.
- docs/adr/README.md lists every ADR exactly once, with the status from its file.
- Requirement IDs (FR-NN, NFR-NN) in docs/requirements/requirements.md are unique.
- Change request IDs (CR-NNN) in docs/requirements/changes.md are unique; every CR-NNN
  cited in the register, docs/roadmap.md or docs/ux/acceptance/*.md has a row there;
  every FR/NFR named in a change request's Requirements column is in the register
  (ai-factory-core ADR-0028). Other files (ADRs, specs, skills) may use CR IDs as examples.

Exit code 0 = ok, 1 = problems found. Standard library only.
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

ADR_DIR = Path("docs/adr")
ADR_INDEX = ADR_DIR / "README.md"
REQUIREMENTS = Path("docs/requirements/requirements.md")
CHANGES = Path("docs/requirements/changes.md")
CITING = (REQUIREMENTS, Path("docs/roadmap.md"))
ACCEPTANCE_DIR = Path("docs/ux/acceptance")
ADR_NAME = re.compile(r"^ADR-(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
INDEX_ROW = re.compile(r"^\|\s*\[ADR-(\d{4})\]\(([^)]+)\)\s*\|[^|]*\|\s*([^|]+?)\s*\|\s*$")
REQ_ROW = re.compile(r"^\|\s*((?:FR|NFR)-\d{2,})\s*\|")
CR_ROW = re.compile(r"^\|\s*(CR-\d{3,})\s*\|")
CR_REF = re.compile(r"\bCR-\d{3,}\b")
REQ_REF = re.compile(r"\b(?:FR|NFR)-\d{2,}\b")
STATUS = re.compile(r"^status:\s*(.+?)\s*$", re.MULTILINE)


def check_adrs(root: Path) -> list[str]:
    errors: list[str] = []
    adr_dir = root / ADR_DIR
    files = sorted(p for p in adr_dir.glob("ADR-*.md"))
    numbers: dict[str, Path] = {}
    statuses: dict[str, str] = {}
    for path in files:
        match = ADR_NAME.match(path.name)
        if not match:
            errors.append(f"bad ADR file name: {path.name} (expected ADR-NNNN-kebab.md)")
            continue
        number = match.group(1)
        if number in numbers:
            errors.append(f"duplicate ADR number {number}: {numbers[number].name}, {path.name}")
        numbers[number] = path
        text = path.read_text(encoding="utf-8")
        status = STATUS.search(text.split("---", 2)[1] if text.startswith("---") else "")
        if not status:
            errors.append(f"{path.name}: missing status in frontmatter")
        else:
            statuses[number] = status.group(1)

    index_path = root / ADR_INDEX
    if not index_path.is_file():
        return errors + [f"missing {ADR_INDEX}"]
    listed: Counter[str] = Counter()
    for line in index_path.read_text(encoding="utf-8").splitlines():
        row = INDEX_ROW.match(line)
        if not row:
            continue
        number, link, status = row.groups()
        listed[number] += 1
        if number not in numbers:
            errors.append(f"index lists ADR-{number}, but no such file exists")
            continue
        if link != numbers[number].name:
            errors.append(f"index link for ADR-{number} is {link}, file is {numbers[number].name}")
        if number in statuses and status != statuses[number]:
            errors.append(f"index status for ADR-{number} is {status!r}, file says {statuses[number]!r}")
    errors += [f"ADR-{n} listed {c} times in index" for n, c in listed.items() if c > 1]
    errors += [f"ADR-{n} missing from index" for n in numbers if n not in listed]
    return errors


def check_requirements(root: Path) -> list[str]:
    path = root / REQUIREMENTS
    if not path.is_file():
        return [f"missing {REQUIREMENTS}"]
    ids = [m.group(1) for line in path.read_text(encoding="utf-8").splitlines()
           if (m := REQ_ROW.match(line))]
    return [f"duplicate requirement ID {i}" for i, c in Counter(ids).items() if c > 1]


def requirement_ids(root: Path) -> set[str]:
    path = root / REQUIREMENTS
    if not path.is_file():
        return set()
    return {m.group(1) for line in path.read_text(encoding="utf-8").splitlines() if (m := REQ_ROW.match(line))}


def check_changes(root: Path) -> list[str]:
    errors: list[str] = []
    path = root / CHANGES
    rows: dict[str, list[str]] = {}
    ids: list[str] = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if match := CR_ROW.match(line):
                ids.append(match.group(1))
                rows[match.group(1)] = [cell.strip() for cell in line.strip().strip("|").split("|")]
    errors += [f"duplicate change request ID {i}" for i, c in Counter(ids).items() if c > 1]

    known = requirement_ids(root)
    for cr, cells in rows.items():
        named = cells[3] if len(cells) > 3 else ""
        errors += [f"{cr} names {req}, which is not in {REQUIREMENTS}"
                   for req in dict.fromkeys(REQ_REF.findall(named)) if req not in known]

    citing = [root / p for p in CITING]
    if (root / ACCEPTANCE_DIR).is_dir():
        citing += sorted((root / ACCEPTANCE_DIR).glob("*.md"))
    missing = "" if path.is_file() else " (file missing)"
    for file in citing:
        if not file.is_file():
            continue
        rel = file.relative_to(root).as_posix()
        for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), start=1):
            for cr in dict.fromkeys(CR_REF.findall(line)):
                if cr not in rows:
                    errors.append(f"{rel}:{number} cites {cr}, which is not in {CHANGES}{missing}")
    return errors


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    failed = False
    for name, check in (("adr", check_adrs), ("requirements", check_requirements),
                        ("changes", check_changes)):
        errors = check(root)
        print(f"[{'FAIL' if errors else 'ok'}] {name}")
        for error in errors:
            print(f"  - {error}")
        failed |= bool(errors)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
