---
name: af-fastapi
description: "Build or change the backend in api/ of a product with the fastapi stack: a domain slice (router, service, repository, schemas, models) for operations of contracts/openapi.yaml, migrations equal to docs/generated/schema.sql, an upstream client, a registry entry for an invariant vector, and fixing a failed contract gate, schema comparison or rule check. Use when writing or changing backend code, an endpoint, a table or migration, a call to another system, settings or logs in a fastapi product."
metadata:
  author: ai-factory-core
  scope: "stack:fastapi"
---

# af-fastapi

The backend is hand-written FastAPI measured against the design-first canon
`contracts/openapi.yaml` (core ADR-0050) and the data model `docs/data-model.md` with its
generated `docs/generated/schema.sql` (core ADR-0038, core ADR-0039, core ADR-0055). Checks, not prose,
hold the rules: ruff runs with `--ignore-noqa` (no comment switches a rule off), mypy strict,
import-linter layers, `tests/rules/` (one test per `MUST` rule, named with its ID), the database
checks and three contract gates. Read `docs/tech.md` and `docs/structure.md`, section "Stack
fastapi", before the first change.

## Build a domain slice

1. **Start from the canon.** Find the operations in `contracts/openapi.yaml`: method, path,
   `operationId`, request and response schemas, error statuses. A missing or wrong operation is
   a change of the canon through its feature's spec (`af-derive-model`), never an edit to make
   the code pass. Done when you can list every status each operation returns.
2. **Models and migration.** Tables come from `docs/data-model.md`. Write typed SQLAlchemy models
   in `api/app/<domain>/models.py` with the constraint names of `schema.sql`. The first migration
   is `uv run python -m scripts.baseline_migration`; later ones
   `uv run alembic revision --autogenerate -m "<change>"`, corrected by hand. Done when
   `uv run python -m scripts.db_checks` passes (one head, models equal the migrations, Squawk, the
   migrations equal `schema.sql`).
3. **Repository** (`repository.py`): the only module with queries; models in, models out.
4. **Service** (`service.py`): a class taking the session as a dependency, holding the rules,
   the transaction and every refusal as `DomainError(code, detail[, status])`.
5. **Schemas and router** (`schemas.py`, `router.py`): Pydantic classes named exactly like the
   canon's schemas; the router validates and maps only, declares every error status with
   `problem_responses(...)`, and is included in `api/app/routes.py` (under `/v1`, behind
   `current_principal`). Done when `uv run python -m scripts.gates all` passes.
6. **Tests.** Service tests without a database; repository and end-to-end tests marked `db`
   (PostgreSQL from `api/compose.yaml`; never SQLite). A field the canon marks `x-invariants`
   gets its registry entry ("Invariant vectors"). Done when `uv run pytest` passes.

## Incorrect / Correct

**The router never touches the database** (import-linter):

```python
# Incorrect – router.py
from sqlalchemy.orm import Session
from app.core.db import get_session
@router.get("/{item_id}")
def get_item(item_id: uuid.UUID, session: Annotated[Session, Depends(get_session)]) -> Item: ...
# Correct – the service takes the session
class ItemService:
    def __init__(self, session: Annotated[Session, Depends(get_session)]) -> None:
        self.session = session
Service = Annotated[ItemService, Depends()]
@router.get("/{item_id}", responses=problem_responses(401, 404, 422))
def get_item(item_id: uuid.UUID, service: Service) -> Item:
    return Item.model_validate(service.get(item_id))
```

**Schemas apart from models; no SQLModel** (ruff `TID251`, core ADR-0052):

```python
# Incorrect
from sqlmodel import SQLModel, Field
class Item(SQLModel, table=True): ...
# Correct – models.py and schemas.py
class Item(Base):
    __tablename__ = "item"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
class Item(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
```

**Decimals are strings with a pattern** (GR-API-001, core ADR-0051): a percent with up to three
decimals is `Percent3`; another precision declares its own type with `DecimalString` and the
canon's pattern.

```python
# Incorrect
share: float
# Correct
from app.core.decimals import Percent3
share: Percent3
Amount = Annotated[Decimal, DecimalString(r"^[0-9]{1,10}(\.[0-9]{1,2})?$")]
```

**Optional fields are nullable in the canon** (`type: [string, "null"]`), `str | None` in the
schema; required ones have no default and no `...`. A closed set of values that may be null is
`Literal["kg", "l", "pcs"] | None` – no `json_schema_extra`; gate 1 reads `null` as one of the
values, as the canon's `enum` lists it.

**Errors are problems with stable codes** (GR-ERR-001..004):

```python
# Incorrect
except IntegrityError:
    return JSONResponse({"error": "duplicate"}, status_code=400)
# Correct
if repository.name_taken(self.session, data.name):
    raise DomainError("item-name-taken", "An item with this name exists.")
```

**Configuration only through `Settings`** (GR-SEC-001): never `os.environ` outside
`app/core/settings.py`; secrets are `SecretStr`.

**Logs are events** (GR-LOG-001..003):

```python
# Incorrect
print(f"created {item.id} for {user.email}")
# Correct
logger.info("item_created", extra={"item_id": str(item.id)})
```

**Other systems only through the upstream factory** (GR-AUTH-001, GR-AUTH-002):

```python
# Incorrect
import httpx
httpx.get(f"{os.environ['RATES_URL']}/rates", headers={"X-Api-Key": key})
# Correct – an entry in contracts/upstreams.yaml, a client in app/integrations/rates/
with upstream.client("rates") as client:
    rates = parse_source("rates", RatesRecord, client.get("/rates").json())
```

`basic` and `api-key` only for `in-idp: false`; the OIDC modes arrive with core US-15. Never
add an inbound Basic or API-key scheme (GR-AUTH-003). Map an upstream's answers only to the
statuses the canon lists for the operation (its 404 to the canon's 404); never invent one such as
502 – a failure the canon does not name stays a 500 until the canon names it (core ADR-0063,
proposed; core US-24, issue #246).
Gate 3 needs a fake of the upstream: override the integration's dependency in
`tests/contract/conftest.py`, never set real URLs or secrets there.

**After production, change a type by expand/contract** (core ADR-0039): add the new column, write
both and backfill, switch reads, drop the old column in a later release. A narrowing change
starts with `require_fits(connection, "SELECT count(*) FROM item WHERE length(name) > 50")`.

## Invariant vectors

A business rule that maps an input to valid or invalid has a vector file
`tests/vectors/<invariant>.json` at the product root, named by the canon's `x-invariants`
(core FR-29, core ADR-0016). `uv run pytest` runs every file against the registry `app/invariants.py`
and fails on a file without an entry, an entry without a file, or a case that disagrees.

- One entry per vector file. It wraps the schema type the endpoint itself uses, with
  `pydantic_check` and a map from Pydantic error types to the vector's `errorCode`s; the rule
  never lives in the registry.
- Assert codes, never messages; the cases live only in the vector file, never copied into a
  test. A wrong case is fixed in the vector file through its feature's spec, not in the check.

```python
# Incorrect – a second copy of the rule, and a message
"discount": lambda value: Valid() if re.match(r"^\d+$", str(value)) else Invalid("must be a number"),
# Correct – app/invariants.py
INVARIANTS: dict[str, Check] = {
    "share": pydantic_check(
        TypeAdapter(Percent3),
        {"decimal_string_pattern": "share-format", "decimal_string_type": "share-type"},
    ),
}
```

## When a gate fails

| Check | What it means | Fix |
|---|---|---|
| gate 1 (structure) | the exported schema differs from the canon | the schema class, field, status or `problem_responses` – not the canon |
| gate 2 (breaking) | the canon breaks its 1.0.0+ version | an additive change, or a new major served beside the old one (a decision) |
| gate 3 (behaviour) | Schemathesis found a response the canon does not allow | the code path that returned it |
| canon check (CI `Contract`) | `contracts/` changed and no spec of the pull request names it | name it in the spec, or revert the canon change |
| schema comparison | the migrations do not produce `schema.sql` | the migration (or the model through `af-derive-model`) |
| `tests/rules` | a `MUST` rule is broken | the code; never weaken the test or the configuration |
| `tests/test_invariants.py` | a vector file lacks its registry entry (or the reverse), or a case got another verdict or code | the entry, or the schema type it wraps; never the vector file to make it pass |

After two failed attempts at the same gate, stop and ask the maintainer (core ADR-0050); do not
try a third variant on your own. Text with a NUL character is already a 422 (`app.core.problems`).

## From FastAPI's own skill (FastAPI 0.165.2, `fastapi/.agents/skills/fastapi`, MIT)

Absorbed parts models may not know (core ADR-0052); the rest of upstream's advice that
conflicts with this stack (SQLModel, Asyncer, FastAPI Cloud) does not apply.

- Endpoints and dependencies are `def` unless every call inside is truly async; blocking code
  in `async def` stalls the event loop.
- Use `Annotated` for parameters and dependencies; no `...` defaults; one HTTP operation per
  function; declare the return type instead of `response_model` when it is the same.
- No Pydantic `RootModel`: use `Annotated[list[int], Field(min_length=1), Body()]`.
- Limit request bodies with `max_body_size` on the app, a router or an operation.
- Stream with `EventSourceResponse` and `ServerSentEvent` (SSE) or `StreamingResponse`; FastAPI
  emits native OpenTelemetry traces when `FASTAPI_OTEL_AUTO_CONFIGURE=true`.
