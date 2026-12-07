"""Contract gates (ai-factory-core ADR-0050): the code is measured against `contracts/openapi.yaml`.

1. structure: a semantic diff (oasdiff) of the canon against the exported `app.openapi()`,
   after a small post-processing step: `anyOf: [<typed schema>, {type: null}]` becomes
   `type: [<type>, "null"]`, `info` is the canon's, Pydantic's `title` and `default: null` are
   dropped, reusable components other than schemas are compared resolved; descriptions,
   examples and `x-` extensions are not compared. `operationId` is the endpoint's name and
   every error status is declared with `problem_responses`, so neither is rewritten. Accepted
   differences live in `contract-allowlist.yaml` (JSON pointers with a reason, under review).
2. breaking: `oasdiff breaking` of the base's canon against this one, from contract 1.0.0
   (ADR-0039); below 1.0.0 it only reports.
3. behaviour: Schemathesis loads the canon file and calls the application
   (`tests/contract/`, on a migrated test database).

The gates skip with a warning while the application exposes no path and the canon does not
exist; a path without a canon fails, and from stage P4 a missing canon fails.

Usage: uv run python -m scripts.gates {structure,breaking,behaviour,all} [--base REF] [--full] [--oasdiff CMD]
Exit code 0 = passed or skipped, 1 = a gate failed, 2 = usage.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import yaml

API = Path(__file__).resolve().parents[1]
ROOT = API.parent
CANON = ROOT / "contracts" / "openapi.yaml"
ALLOWLIST = API / "contract-allowlist.yaml"
ROADMAP = ROOT / "docs" / "roadmap.md"
OASDIFF_IMAGE = (
    "tufin/oasdiff:v1.42.0@sha256:e40b7fc48900e9d25da18a3dfe0d81b6df2ffa15f3e118b93ee75292ce3b7f6e"
)
LATE_STAGES = {"P4", "P5"}
FIX_THE_CODE = (
    "Fix the code, not contracts/openapi.yaml: the canon changes only with its feature's spec. "
    "After two failed attempts, stop and ask the maintainer (ADR-0050)."
)


def warn(title: str, message: str) -> None:
    print(f"::warning title={title}::{message}")


def current_stage() -> str | None:
    if not ROADMAP.is_file():
        return None
    section = ROADMAP.read_text(encoding="utf-8").split("## Stage", 1)
    match = re.search(r"^- Current:\s*(\S+)", section[1], re.MULTILINE) if len(section) == 2 else None
    return match.group(1) if match else None


def exported() -> dict[str, Any]:
    from app.main import create_app  # the application is imported only when a gate runs

    return copy.deepcopy(create_app().openapi())


def precondition() -> str | None:
    """None when the gates run; "skip" while nothing is exposed; otherwise the failure."""
    if CANON.is_file():
        return None
    paths = exported().get("paths") or {}
    if current_stage() in LATE_STAGES:
        return f"stage {current_stage()}: a product that provides api needs contracts/openapi.yaml (FR-014 of core spec 195)"
    if paths:
        return f"the application exposes {len(paths)} path(s) but contracts/openapi.yaml does not exist; derive the contract first (af-derive-model)"
    return "skip"


def normalise(node: object) -> object:
    """Remove what FastAPI and Pydantic add without meaning for the contract."""
    if isinstance(node, list):
        return [normalise(item) for item in node]
    if not isinstance(node, dict):
        return node
    result = {
        key: normalise(value)
        for key, value in node.items()
        if not (key == "title" and isinstance(value, str)) and not (key == "default" and value is None)
    }
    any_of = result.get("anyOf")
    if isinstance(any_of, list) and len(any_of) == 2 and {"type": "null"} in any_of:
        other = next(item for item in any_of if item != {"type": "null"})
        if isinstance(other, dict) and isinstance(other.get("type"), str) and "$ref" not in other:
            merged = {k: v for k, v in result.items() if k != "anyOf"}
            merged.update(other)
            merged["type"] = [other["type"], "null"]
            if isinstance(other.get("enum"), list):  # Literal[...] | None: null is a value too
                merged["enum"] = [*other["enum"], None]
            return merged
    return result


def align_export(canon: dict[str, Any], export: dict[str, Any]) -> dict[str, Any]:
    """Take `info` from the canon: the contract's version is the canon's, not the application's.

    Nothing else is rewritten: an `operationId` is the endpoint function's name, and every error
    status (422 included) is declared with `problem_responses`, so a missing declaration shows
    up as a difference to fix in the code (FastAPI's automatic 422 then never appears)."""
    export["info"] = copy.deepcopy(canon.get("info") or {})
    return export


def remove_pointer(document: dict[str, Any], pointer: str) -> None:
    parts = [p.replace("~1", "/").replace("~0", "~") for p in pointer.lstrip("/").split("/")]
    node: Any = document
    for part in parts[:-1]:
        node = node.get(part) if isinstance(node, dict) else None
        if node is None:
            return
    if isinstance(node, dict):
        node.pop(parts[-1], None)


def allowlisted(canon: dict[str, Any], export: dict[str, Any]) -> list[str]:
    if not ALLOWLIST.is_file():
        return []
    entries = yaml.safe_load(ALLOWLIST.read_text(encoding="utf-8")) or []
    problems = []
    for entry in entries:
        if not isinstance(entry, dict) or not entry.get("pointer") or not entry.get("reason"):
            problems.append(f"{ALLOWLIST.name}: every entry needs a pointer and a reason: {entry!r}")
            continue
        for document in (canon, export):
            remove_pointer(document, str(entry["pointer"]))
    return problems


OASDIFF_COMMAND: list[str] = []  # --oasdiff "<command>" replaces the pinned image (a local binary)


def oasdiff(*args: str, files: dict[str, dict[str, Any]]) -> subprocess.CompletedProcess[str]:
    """Run oasdiff from the pinned image, or the command given with --oasdiff."""
    with tempfile.TemporaryDirectory() as tmp:
        for name, content in files.items():
            (Path(tmp) / name).write_text(json.dumps(content, indent=1), encoding="utf-8")
        if OASDIFF_COMMAND:
            argv = [*OASDIFF_COMMAND, *(a.replace("{dir}", tmp) for a in args)]
        else:
            argv = [
                "docker",
                "run",
                "--rm",
                "-v",
                f"{tmp}:/w",
                OASDIFF_IMAGE,
                *(a.replace("{dir}", "/w") for a in args),
            ]
        return subprocess.run(argv, capture_output=True, text=True, check=False)


def load_canon(text: str | None = None) -> dict[str, Any]:
    data = yaml.safe_load(text if text is not None else CANON.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit("contracts/openapi.yaml is not a mapping")
    return data


def as_document(value: object) -> dict[str, Any]:
    """A normalised document; reusable components other than schemas and security schemes go,
    because oasdiff compares the operations with their references resolved."""
    assert isinstance(value, dict)
    components = value.get("components") or {}
    reusable = {k: v for k, v in components.items() if k not in {"schemas", "securitySchemes"}}

    def inline(node: object) -> object:
        if isinstance(node, list):
            return [inline(item) for item in node]
        if not isinstance(node, dict):
            return node
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith("#/components/"):
            kind, _, name = ref.removeprefix("#/components/").partition("/")
            if kind in reusable and name in reusable[kind]:
                return inline(copy.deepcopy(reusable[kind][name]))
        return {key: inline(item) for key, item in node.items()}

    value["paths"] = inline(value.get("paths") or {})
    for key in reusable:
        components.pop(key)
    return value


def gate_structure() -> list[str]:
    canon = load_canon()
    export = align_export(canon, exported())
    canon, export = as_document(normalise(canon)), as_document(normalise(export))
    problems = allowlisted(canon, export)
    result = oasdiff(
        "diff",
        "{dir}/canon.json",
        "{dir}/export.json",
        "--fail-on-diff",
        "--exclude-elements",
        "description,examples,extensions,title,summary,servers,tags",
        files={"canon.json": canon, "export.json": export},
    )
    if result.returncode == 1:
        problems.append(
            f"gate 1 (structure): the application differs from the canon:\n{result.stdout}\n{FIX_THE_CODE}"
        )
    elif result.returncode:
        problems.append(f"gate 1 (structure): oasdiff failed ({result.returncode}): {result.stderr.strip()}")
    return problems


def version_at_least_1(document: dict[str, Any]) -> bool:
    match = re.match(r"(\d+)\.", str((document.get("info") or {}).get("version", "0.")))
    return match is not None and int(match.group(1)) >= 1


def gate_breaking(base: str | None) -> list[str]:
    if base is None:
        print("::notice title=Gate 2 (breaking)::no base revision (not a pull request); nothing to compare")
        return []
    shown = subprocess.run(
        ["git", "show", f"{base}:contracts/openapi.yaml"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if shown.returncode:
        print(f"::notice title=Gate 2 (breaking)::{base} has no contracts/openapi.yaml; nothing to compare")
        return []
    before, after = load_canon(shown.stdout), load_canon()
    result = oasdiff(
        "breaking",
        "{dir}/base.json",
        "{dir}/head.json",
        "--fail-on",
        "ERR",
        files={"base.json": before, "head.json": after},
    )
    if not version_at_least_1(before):
        if result.stdout.strip():
            print(f"::notice title=Gate 2 (breaking)::contract below 1.0.0, reported only:\n{result.stdout}")
        return []
    if result.returncode == 1:
        return [
            f"gate 2 (breaking): the canon breaks contract {before['info']['version']}:\n{result.stdout}\n"
            "A breaking change raises the major version and keeps the old one served (ADR-0039)."
        ]
    if result.returncode:
        return [f"gate 2 (breaking): oasdiff failed ({result.returncode}): {result.stderr.strip()}"]
    return []


def gate_behaviour(full: bool) -> list[str]:
    examples = "100" if full else "25"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-m",
            "contract",
            "tests/contract",
            "-q",
            f"--contract-examples={examples}",
        ],
        cwd=API,
        check=False,
    )
    if result.returncode:
        return [
            f"gate 3 (behaviour): the application does not behave as the canon says (above). {FIX_THE_CODE}"
        ]
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("gate", choices=("structure", "breaking", "behaviour", "all"))
    parser.add_argument("--base", help="the pull request's base revision, for gate 2")
    parser.add_argument(
        "--full", action="store_true", help="gate 3 with the full number of examples (nightly)"
    )
    parser.add_argument("--oasdiff", help="a command that runs oasdiff instead of the pinned image")
    args = parser.parse_args(argv)
    if args.oasdiff:
        OASDIFF_COMMAND[:] = shlex.split(args.oasdiff)
    state = precondition()
    if state == "skip":
        warn(
            "Contract gates skipped",
            "the application exposes no path and contracts/openapi.yaml does not exist yet",
        )
        return 0
    if state is not None:
        print(f"error: {state}", file=sys.stderr)
        return 1
    problems: list[str] = []
    if args.gate in ("structure", "all"):
        problems += gate_structure()
    if args.gate in ("breaking", "all"):
        problems += gate_breaking(args.base)
    if args.gate in ("behaviour", "all"):
        problems += gate_behaviour(args.full)
    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    if not problems:
        print(f"contract gates: ok ({args.gate})")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
