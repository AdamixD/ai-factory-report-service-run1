# Observations about ai-factory-core

Lessons from piloting this product, for core (vault task F3.1). Each one names the core
version it was seen on and what core could change.

## 2026-12-07 – creating the product from v0.2.0

1. **A product created from v0.2.0 starts with a red `develop`** (core #296). The `Secrets`
   job finds 5 "secrets" in the digests of `.factory/manifest.json`; v0.2.0 has no
   `.gitleaks.toml`. Because `scripts/merge-pr.sh` refuses any merge into a red base, the fix
   cannot go through the merge train: the first product pull request needs a manual override.
   Core could ship the fix as a patch release, or let the merge train accept a red base when
   the only failing check is fixed by the pull request itself.
   Outcome: core v0.2.1 brought `.gitleaks.toml` (core ADR-0067). The sync pull request (#5)
   was merged by hand on 2026-12-07 with the maintainer's consent, because of item 8.
2. **The first push runs no CI.** `git push -u origin develop main` into a new repository
   started no workflow (the same happened in formula-maker, which then used
   `workflow_dispatch`). `bootstrap.md` step 7 ("wait for the `ci` run on `develop`")
   assumes a run that never comes. The runbook could say to dispatch `ci` and the stack
   workflows once, or the bootstrap could push `main` first and `develop` after.
3. **`bootstrap.md` step 2 uses the SSH URL** (`--json sshUrl`). On a machine without SSH
   keys for GitHub the first push fails with "Host key verification failed"; the other
   clones use HTTPS. The runbook could use `url` (HTTPS) or `gh repo clone`-style
   detection.
4. **Adding a product to `.github/sync-products.json` takes the full Spec Kit path.** The
   one-line change is outside `docs/`, so CI `Spec artefacts` asks for spec, plan and tasks.
   `docs/runbooks/sync-app.md` §4 does not say which path. A lean path for this file (or a
   script that adds the entry) would fit the size of the change.
5. **`docs/product.md` is referenced but not created.** `bootstrap.md` and `af-grilling`
   read `docs/product.md`, but the product template has none, and formula-maker has none.
   Core could add a template stub or drop the references.
6. **The `fastapi` image will need native libraries for PDF.** ADR-0001 chooses WeasyPrint,
   which needs Pango, HarfBuzz, fontconfig and fonts in the container. Core US-26 (the
   production image) could let a product declare extra system packages instead of editing a
   managed Dockerfile.
7. **The order of the sync list and the release matters.** A product added to
   `.github/sync-products.json` after a release tag gets that release only by a local sync
   (`docs/runbooks/product-sync.md` §1) or by a dispatch; the runbook could say which to
   use for a product created from an older tag.

## 2026-12-07 – syncing to v0.2.1

8. **`Core sync` does not start on a public product repository** (core #307). On every pull
   request, `core-sync.yml` (`pull_request_target`, core ADR-0064) ends in `startup_failure`:
   GitHub restricts `pull_request_target` on public repositories unless the repository's
   Actions policy allows it. The merge train then refuses every pull request into `develop`
   ("no Core sync check run"), not only sync pull requests. formula-maker hits the same
   (formula-maker#59). Core could name the setting in `bootstrap.md` and check it at init,
   or move the check to a trigger that runs without the setting.
   Outcome: on 2026-12-07 the maintainer allowed `pull_request_target` in the repository's
   Actions policy (allowed events); `Core sync` then ran on #3 and the merge train merged it.

## 2026-12-07 – deriving contract v1 (US-01)

9. **A contract-first pull request cannot be green in a fastapi product** (core #311). Once
   `contracts/openapi.yaml` and `docs/generated/schema.sql` exist, CI `API database` needs
   migrations that produce the schema and an application that serves every canon operation
   (gates 1 and 3); the allowlist covers only gate 1. "Derive the contract at P3, build the
   backend at P4" therefore fails here; US-01 absorbed US-02 and US-03 so that the contract
   lands with its implementation. Core could let a canon run ahead of the code at P3, or
   document the combined path.
10. **The logical model has no binary type** (core #309). A product that stores files (here
    the rendered report) cannot model a `bytea` column, because the migrations must equal
    `schema.sql`; report-service stores base64 in `text` until core adds one.
11. **The formula-sheet hand-over differs in decimals.** formula-maker's contract 0.1.0
    (`getFormulaSheet`) carries shares and masses as JSON numbers; core ADR-0051 and
    GR-API-001 require strings with a pattern, which report-service's contract uses. formula-maker
    has to move to strings before it calls report-service (its P4).

## 2026-12-08 – building US-01 on the fastapi stack

12. **A canon written by hand differs in form from what the stack exports** (AdamixD/ai-factory-core#316). Gate 1 compares
    the canon with FastAPI's export after a small normalisation, so the canon of US-01 had to
    take the stack's form where the meaning was equal: OpenAPI `3.1.0`, the stack's `Problem`
    (`code`, a `ProblemError` component, nullable fields), named components for nested objects
    (`Phase`, `Deviation`, `Supersession`), a nullable object as `anyOf [$ref, null]`, and the
    path parameter on each operation. `af-derive-model` could derive the canon in that form
    from the start (its contract rules), or gate 1 could normalise more of these forms.
13. **The logical model has no 64-bit integer, and Squawk rejects `integer`**
    (AdamixD/ai-factory-core#315). `db_checks` fails on `prefer-bigint-over-int` for every
    `integer` column of the generated schema, so a product cannot keep an integer column
    without a decision outside the model.
14. **Core's default for malformed JSON is 422, a canon may say 400** (AdamixD/ai-factory-core#317). `app/core/problems.py`
    and `tests/rules/test_error_rules.py` turn an unparsable body into 422; report-service's
    canon (grilling round 1) declares 400, so both changed in the product. Core could choose
    one status for all products or make it a stack setting.
15. **A single-member `oneOf` with a discriminator has no direct Pydantic form** (in #316). With one
    report type, `ReportRequest` exports the canon's `oneOf` through a JSON-schema hook that
    calls Pydantic's generator; core's fastapi skill could show the pattern for a union that
    starts with one member.
16. **Starlette answers a declared oversize body in plain text** (AdamixD/ai-factory-core#318). A route's `max_body_size`
    gives a problem document only for a streamed body; for a `Content-Length` over the limit
    Starlette sends `text/plain` 413, so `create_app` checks the length first. The stack's
    `create_app` could do this for every product (GR-ERR-003).
