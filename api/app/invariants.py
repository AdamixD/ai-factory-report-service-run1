"""The invariant registry (ai-factory-core FR-29, ADR-0016).

Each vector file `tests/vectors/<invariant>.json` at the product root, by its invariant name,
mapped to the check that runs its cases (`tests/test_invariants.py`). The runner fails on a
vector file without an entry and on an entry without a file. An entry only wraps the domain
type the API itself uses (a schema type with `pydantic_check`, or a function) and translates
its outcome into the vector's error code; the rule itself never lives here. It mirrors the
web's `src/domain/invariants.ts`:

    from pydantic import TypeAdapter

    from app.core.decimals import Percent3
    from app.core.invariants import pydantic_check

    INVARIANTS: dict[str, Check] = {
        "share": pydantic_check(
            TypeAdapter(Percent3),
            {"decimal_string_pattern": "share-format", "decimal_string_type": "share-type"},
        ),
    }
"""

from __future__ import annotations

from pydantic import TypeAdapter

from app.core.invariants import Check, pydantic_check
from app.reports.schemas import FORMAT_NOT_SUPPORTED, TYPE_NOT_SUPPORTED, ReportKind

INVARIANTS: dict[str, Check] = {
    # BR-04: the type and format of `ReportRequest` (the same annotated types), which refuse
    # with the vector's codes as their Pydantic error types.
    "report-type-format": pydantic_check(
        TypeAdapter(ReportKind),
        {TYPE_NOT_SUPPORTED: TYPE_NOT_SUPPORTED, FORMAT_NOT_SUPPORTED: FORMAT_NOT_SUPPORTED},
    ),
}
