---
name: af-derive-model
description: "Derive the logical data model docs/data-model.md, the generated DDL docs/generated/schema.sql and the first API contract contracts/openapi.yaml (0.x) from the domain model, the accepted prototype or the source materials (stage P3), and change them later (P3–P5) when a column, type, key or relationship changes. Use when the product reaches P3, when asked for the data model, the database schema or the API contract, or when a field's type, precision, length or enumeration must change after P3."
metadata:
  author: ai-factory-core
  scope: "kind:product"
---

# af-derive-model

This skill owns the product's logical data model (core FR-28, core ADR-0025,
core ADR-0038, core ADR-0039): **derive**, never invent. Every table, column, path
and schema traces to a GLOSSARY term, an FR, a business rule, a prototype schema or
a source.

```text
docs/domain-model.md ─┐
web/src/domain/*.ts ──┼─> docs/data-model.md ─┬─> docs/generated/schema.sql (generated)
docs/sources/ (no UI)                          └─> contracts/openapi.yaml (0.x) ─> validator
tests/vectors/*.json ─────────────────────────────> x-invariants in the contract (core FR-29)
```

`docs/data-model.md` stays the source of truth at every stage; `schema.sql` is generated
from it and never edited; migrations of the backend stack (P4) apply it, they never define
it. Formats: the conceptual model in `af-grilling`'s `references/domain-model-format.md`,
the logical model in [references/data-model-format.md](references/data-model-format.md),
the contract in [references/contract-rules.md](references/contract-rules.md), the invariant
vectors in `tests/vectors/README.md` (the backend passes them at P4, core ADR-0016).

## Pick the mode

- **Derive**: stage P3, no `docs/data-model.md` yet (the roadmap's derivation task).
- **Change**: stage P3, P4 or P5 and `docs/data-model.md` exists: a column, type,
  precision, length, enumeration, key or relationship changes, or a new source version
  changes a type.

Check the gate first: read `.factory/factory.yaml` and `docs/roadmap.md`.

- Stage before P3: stop, write nothing. Before P3 a type lives in the prototype's schemas
  and changes through `af-prototype` like any prototype change (core ADR-0039); the data
  model comes at P3 (`af-prototype` acceptance, then `af-roadmap`). Name the stage and
  the missing step.
- Derive for a product with a UI (`ui` in `.factory/capabilities.json`, core ADR-0047): an acceptance record `docs/ux/acceptance/prototype-vN.md` must
  exist; use the latest. Otherwise stop and name `af-prototype` acceptance.

## Derive (P3)

1. **Read the inputs.** `docs/GLOSSARY.md`, `docs/domain-model.md`, the FR rows of the
   register; with a UI the Zod schemas in `web/src/domain/` and the mock handlers at
   the accepted commit, with the record's changes requested; without a UI the archived
   sources that describe the API (API collections, sample payloads, partner contracts;
   their `content.md` or originals); the invariant vectors `tests/vectors/*.json` and, with
   a UI, their registry `web/src/domain/invariants.ts`. Done when you know every concept
   the product stores and every rule that already has a vector.
2. **Complete the domain model** in its format: every concept with its system of record
   and whether it is stored, every relationship with both phrases and both cardinalities,
   the business rules `BR-NN`, the lifecycles. A gap (a concept with no attributes, a
   relationship with an unknown cardinality, a limit no FR or source fixes) is a question
   for the maintainer, asked with your recommendation before writing. Done when no gap is
   open.
3. **Start the feature.** The data model and the contract land in one pull request on
   the full Spec Kit path, because it adds `contracts/`: feature grilling
   (`af-grilling`), then `/speckit-specify` with the roadmap item's issue, which creates
   the `feat/` branch. Write the files below on that branch. Done when you are on the
   feature branch.
4. **Write `docs/data-model.md`** in the logical format: a table per stored concept, a
   relationship row per foreign key, the data class and the meaning of every column,
   computed values for what the product returns without storing. Done when every stored
   concept has a table, every value it only computes has a section, every column has a
   meaning and an origin, and every column holding personal data has its class.
5. **Generate the DDL**: `python3 scripts/data_model_ddl.py`, then
   `python3 scripts/data_model_ddl.py --check`. Fix the model for every error it names;
   never edit `docs/generated/schema.sql`. Done when the check passes (a product that
   stores nothing has no `schema.sql`).
6. **Write `contracts/openapi.yaml`** by the contract rules; a draft the feature's plan
   puts in `specs/<feature>/contracts/` changes in the same pull request as the canon.
   Fixed-precision decimals are `type: string` with a `pattern` (core ADR-0051, GR-API-001),
   also when the prototype held a number; an optional field is `type: [<type>, "null"]`.
   The feature's `spec.md` names every file of `contracts/` it changes (CI `Contract`, canon
   check, core ADR-0050). Done when every resource of the data model the product exposes has
   its paths and schemas.
7. **Complete and map the invariant vectors** (core FR-29):
   - every business rule `BR-NN` that maps an input to valid or invalid (a limit, a
     precision, a sum, a uniqueness within an object) has `tests/vectors/<invariant>.json`
     citing it in `rules`; write the missing ones in the format of `tests/vectors/README.md`
     (at least one valid and one invalid case, one condition per invalid case, decimals as
     strings, kebab-case error codes) and, with a UI, the registry entry in
     `web/src/domain/invariants.ts` that wraps the prototype's export (`af-prototype`'s
     `references/build.md`);
   - with a UI, a fixed-precision decimal the prototype still holds as a number moves
     to a string with the contract's pattern in its domain schema, with its edges (the
     form's conversion, sums in integer units), so that the vectors' string inputs and the
     contract agree (core ADR-0051);
   - a rule that is not of that kind (a lifecycle, an approval, a computed value without a
     verdict) gets no vector: name it with the reason in the report;
   - the schema or property of the contract that enforces each invariant names it:
     `x-invariants: [<invariant>]`, in that flow form on one line;
   - the field validation errors of the operations that accept it carry the vector's
     `errorCode` as `code` (the contract rules, "Errors").

   Done when every rule of that kind has a vector, every vector is named by an
   `x-invariants`, and, with a UI, `npm test` passes in `web/`.
8. **Validate**:
   ```bash
   python3 scripts/data_model_ddl.py --check
   uvx --from 'openapi-spec-validator==0.9.0' openapi-spec-validator contracts/openapi.yaml
   python3 scripts/ci/check_contract.py --base origin/develop
   python3 scripts/ci/check_vectors.py
   ```
   Done when all four pass.
9. **Compare with the prototype** (with a UI): for each Zod schema and its contract
   schema, compare field names, types, formats, required-ness, limits, enumerations and
   error codes. A decimal moved from a number to a string in step 7 is decided
   (core ADR-0051): list it, but do not ask about it.
   List every difference with your recommendation (usually the contract follows the
   accepted prototype, unless an FR or a source says otherwise) and ask the maintainer
   which is right. Fix the model and the contract, or record the prototype change as a
   follow-up. Done when no difference is undecided.
10. **Report**: the tables and the endpoints in a few lines, the vectors added and the rules
    without a vector (with the reason), the decisions taken, that data
    architects can review the model from `docs/generated/schema.sql` (in erwin: Reverse
    Engineer from the script), and the next step: run `af-roadmap` to pass the P3 gate.

## Change (P3–P5)

The router sends a "model change" here after grilling settled it (`af-factory`'s
`references/paths.md`).

1. **Name the kind** of change with the maintainer (core ADR-0039) before any file
   changes:

   | Kind | Example | What changes |
   |---|---|---|
   | upstream representation | a supplier sends a decimal as a string | a new source version `SRC-NN@vN` (`af-intake`), the adapter and its tests; `docs/data-model.md` only in Origin, unless the meaning changes |
   | our model | `decimal(5,2)` → `decimal(7,3)`, `text` → `enum(...)` | `docs/data-model.md`, the generated `schema.sql`, the contract, a migration from P4 |
   | API representation | a field's type in `contracts/openapi.yaml` | the contract and its version |

   When an FR or NFR states what changes (a precision, a limit), the wording changes
   first through `af-requirements` (a change request); otherwise the change is a task.
   Done when the kind and the requirement path are settled.
2. **Work on the full path**: the change lands on a `feat/` branch through
   `/speckit-specify`, because the contract changes. Done when you are on the branch.
3. **Change the models**: `docs/data-model.md` in its format, and `docs/domain-model.md`
   when a concept, relationship, rule or lifecycle changes. Regenerate with
   `python3 scripts/data_model_ddl.py` and pass `--check`. Done when both models agree and
   the check passes.
4. **Change the contract** and its version: until the backend is accepted the `0.x`
   rule of the contract rules (a breaking change, such as a narrower type or a new
   enumeration, bumps `x`); from `1.0.0` the backend stack's rule (core ADR-0039).
   Validate as in Derive step 8. Done when the validator and `check_contract.py` pass.
5. **Keep the vectors in step** (core FR-29): when the change alters a rule's limit,
   precision or enumeration, change the cases of its vector file (a new boundary, a new
   error code), the registry entry when the wrapped export changes (with a UI), and its
   `x-invariants`; a new rule of the input kind gets its vector as in Derive step 7. Done
   when `python3 scripts/ci/check_vectors.py` passes and, from P4, the backend's runner
   and, with a UI, `npm test` pass.
6. **Name what the plan needs** from P4, when a database already holds the data: the
   migration that applies the change, and for a narrowing change (a shorter length, a
   lower precision, a smaller range, `text` to `enum`) the one-off check that counts the
   rows that would not fit, with the conversion for them; for data in production the
   expand/contract steps (add the new column, write both and backfill, switch reads, drop
   the old column in a later release). The backend stack implements them. Done when the
   plan or the reply names each.
7. **Report**: the kind, the files changed, the vectors changed, the contract version, the migration and data
   check the plan needs, and the next step of the full path (`af-code-review`).
