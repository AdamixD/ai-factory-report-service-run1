# Data model format (`docs/data-model.md`)

The **logical** model (core ADR-0038), independent of the engine: **tables** for what the
product stores (columns, keys, constraints, data classes, meanings) and **computed values**
for what it returns without storing. It is derived from the conceptual model
`docs/domain-model.md` (format: `af-grilling`'s `references/domain-model-format.md`) and stays
the source of truth at every stage (core ADR-0039). `scripts/data_model_ddl.py` generates
`docs/generated/schema.sql` from it; CI `Data model` fails on a format error or an outdated
`schema.sql`. Migrations and indexes for performance belong to the backend stack (P4).

## Example

~~~markdown
# Data model – rental-desk

The logical relational model of what rental-desk stores. Derived from
`docs/domain-model.md`, prototype v1 (`docs/ux/acceptance/prototype-v1.md`) and
the register. Terms: `docs/GLOSSARY.md`.

```mermaid
erDiagram
  CUSTOMER ||--o{ RENTAL : places
  RENTAL ||--|{ RENTAL_LINE : contains
  RENTAL_LINE ||--o{ DAMAGE_REPORT : "results in"
```

## Relationships

| Parent | Child | Foreign key | Phrase (parent → child) | Phrase (child → parent) | Cardinality (parents per child : children per parent) | On delete |
|---|---|---|---|---|---|---|
| customer | rental | customer_id | places | is placed by | 1 : 0..n | restrict |
| rental | rental_line | rental_id | contains | is part of | 1 : 1..n | cascade |
| rental_line | damage_report | rental_line_id | results in | results from | 1 : 0..n | restrict |

## customer
**Customer** – A person or company that rents equipment.
Concept: customer · System of record: rental-desk

| Column | Type | Null | Key | Constraint | Class | Meaning | Origin |
|---|---|---|---|---|---|---|---|
| id | uuid | no | PK | – | – | Identifier of the customer. | – |
| display_name | text | no | – | length 1..200 | personal | Name shown on rentals and invoices. | FR-01; GLOSSARY customer |
| email | text | no | UK | length 3..320 | personal | Address for rental confirmations. | FR-01; `web/src/domain/customer.ts` |
| phone | text | yes | – | length 5..30 | personal | Number to call about a late return. | FR-06 |
| tax_id | text | yes | – | length 5..20 | confidential | Tax number of a company customer. | SRC-01@v1 §2 |
| created_at | timestamp | no | – | – | – | When the customer was registered. | – |

## rental
**Rental** – An agreement under which a customer borrows equipment items for a period.
Concept: rental · System of record: rental-desk

| Column | Type | Null | Key | Constraint | Class | Meaning | Origin |
|---|---|---|---|---|---|---|---|
| id | uuid | no | PK | – | – | Identifier of the rental. | – |
| customer_id | uuid | no | FK → customer.id | – | – | The customer who placed the rental. | FR-01 |
| status | enum(draft, active, returned, closed, cancelled) | no | – | – | – | Stage of the rental in its lifecycle. | FR-02; GLOSSARY rental |
| starts_on | date | no | – | – | – | First day of the rental. | FR-02 |
| ends_on | date | no | – | check: ends_on >= starts_on | – | Last day of the rental. | FR-02; BR-02 |
| deposit | decimal(10,2) | no | – | >= 0 | – | Deposit paid at hand-over, in PLN. | FR-04; SRC-01@v1 §3 |
| created_at | timestamp | no | – | – | – | When the rental was drafted. | – |

## rental_line
**Rental Line** – One equipment item covered by a rental.
Concept: relationship rental covers equipment item · System of record: rental-desk

| Column | Type | Null | Key | Constraint | Class | Meaning | Origin |
|---|---|---|---|---|---|---|---|
| id | uuid | no | PK | – | – | Identifier of the rental line. | – |
| rental_id | uuid | no | FK → rental.id, UK(rental_id, equipment_code) | – | – | The rental that covers the item. | FR-02 |
| equipment_code | text | no | UK(rental_id, equipment_code) | pattern ^EQ-[0-9]{6}$, rule: covered by at most one active rental (BR-01) | – | Asset code of the equipment item in the asset register. | SRC-02@v1 §Assets; asset register |
| daily_rate | decimal(10,2) | no | – | > 0 | – | Daily rate agreed for the item, in PLN. | FR-04 |

## damage_report
**Damage Report** – A record of damage found on an equipment item when it is returned.
Concept: damage report · System of record: rental-desk

| Column | Type | Null | Key | Constraint | Class | Meaning | Origin |
|---|---|---|---|---|---|---|---|
| id | uuid | no | PK | – | – | Identifier of the damage report. | – |
| rental_line_id | uuid | no | FK → rental_line.id | rule: a line of a returned rental (BR-03) | – | The returned item the damage was found on. | FR-05 |
| severity | enum(minor, major, total_loss) | no | – | – | – | How badly the item is damaged. | SRC-01@v1 §4 |
| description | text | no | – | length 1..2000 | – | What the damage is and where. | FR-05 |
| repair_cost | decimal(10,2) | yes | – | range 0..100000 | – | Estimated repair cost, in PLN. | FR-05 |
| reported_at | timestamp | no | – | – | – | When the damage was recorded. | – |

## Computed values

### rental_price
The total price of a rental, computed on request and not stored.

Computed from: the rental's lines (`rental_line.daily_rate`) and the number of days
from `rental.starts_on` to `rental.ends_on`.

| Field | Type | Null | Constraint | Origin |
|---|---|---|---|---|
| rental_id | uuid | no | an existing rental | FR-04 |
| amount | decimal(12,2) | no | >= 0 | FR-04 |
~~~

## Parts

| Part | Rule |
|---|---|
| Header | `# Data model – <product>`, one paragraph naming what it is derived from |
| Diagram | Mermaid `erDiagram` (crow's foot) with tables and relationships only, no attributes; names in upper snake case; label = the phrase parent → child |
| Relationships | `## Relationships`, one row per foreign key: Parent, Child, Foreign key (a column of the child), both phrases, Cardinality `<parents per child> : <children per parent>` = `1` or `0..1` : `0..n` or `1..n`, On delete `restrict`, `cascade` or `set null`. Parent `1` → the foreign key is `Null: no`; `0..1` → `yes`; `set null` needs `yes`. A minimum of `1..n` children is not enforceable in DDL: the application enforces it |
| Table section | `## <table>`, then `**<Logical Name>** – <definition>`, then `Concept: <concept> · System of record: <owner>`, then the column table with exactly the header of the example |
| Type | `uuid`, `text`, `integer`, `decimal(p,s)`, `boolean`, `date`, `timestamp`, `enum(a, b)`, `json` |
| Null | `yes` or `no` |
| Key | `PK` (several columns: a composite key); `UK`; `UK(<col>, <col>)` written on every member; `FK → <table>.<column>` to a single-column PK or UK; several separated by commas; `–` when none |
| Constraint | comma-separated: `length a..b` (text), `range a..b`, `> x`, `>= x`, `< x`, `<= x` (integer, decimal), `pattern <regex>` (text; write a bar as `\|`; a comma stays in the regex unless what follows it starts another constraint), `check: <column> <op> <column>` (same ordered type; op `>=`, `<=`, `>`, `<`, `<>`), `rule: <text>` (a rule a check cannot hold: across tables or a process; cites its `BR-NN`; a comma stays in the text as in `pattern`); `–` when none |
| Class | `–`, `personal` (identifies a person), `special` (a special category of GDPR art. 9), `confidential` (a business secret) |
| Meaning | one sentence: what the value is, with its unit; required for every column |
| Origin | at least one of: a GLOSSARY term, an FR ID, a `BR-NN`, a prototype schema file, a source citation `SRC-NN@vN §<section>`; `–` only for `id` and `*_at` columns |

## Rules

- Every concept of `docs/domain-model.md` that the product stores (`Stored by this
  product: yes`) is a table; the line `Concept:` names it, or `relationship <phrase>` for a
  table that resolves a many-to-many relationship (named after the relationship). A concept
  owned by another system is never a table: it is a reference column (`equipment_code`,
  `<concept>_id`) whose Origin names the owner.
- The definition is the GLOSSARY's meaning, copied unchanged; the same text stands in the
  domain model's Concepts table.
- A lifecycle becomes a status column with an `enum` of its states.
- Every business rule `BR-NN` is cited: in a `check:`, a `rule:` or an Origin.
- Precision and limits come from an FR, a business rule or a source, never a default; a
  missing one is a question for the maintainer.
- Names are the GLOSSARY's English terms, singular; tables and columns in lower snake case;
  the logical name is the name in Title Case with `ID`, `URL`, `VAT` upper case (`Customer
  ID`); no other abbreviation; no PostgreSQL reserved word; at most 63 bytes. A foreign key
  column is `<parent>_id` or `<role>_<parent>_id`.

## Generated DDL

`python3 scripts/data_model_ddl.py` writes `docs/generated/schema.sql` (PostgreSQL 16);
`--check` writes nothing and fails on a format error or an outdated file. Never edit
`schema.sql`; change the model and regenerate it in the same commit.

- Types: `uuid`, `text`, `integer`, `boolean`, `date` unchanged; `decimal(p,s)` →
  `numeric(p,s)`; `timestamp` → `timestamp with time zone`; `json` → `jsonb`; `enum(...)` →
  `text` with a check.
- Constraint names: `pk_<table>`, `uk_<table>_<columns>`, `ck_<table>_<column>`,
  `ck_<table>_<column>_enum`, `fk_<child>_<parent>` or `fk_<child>_<parent>_<role>`; a
  name over 63 bytes is an error.
- Comments: a table gets `<Logical Name>: <definition>`; a column `<Logical Name>:
  <meaning>`, then `Class: <class>.` and `Rule: <text>.` when present; a foreign key both
  phrases with the logical names and the cardinality.
- Computed values are not in the DDL. A model with `No stored entities` has no
  `schema.sql`.

## Modelling tools

The repository is the source of truth: a change made in a modelling tool comes back as a
change of `docs/domain-model.md` or `docs/data-model.md`, never as an edited `schema.sql`.
Data architects SHOULD review the model from `schema.sql` at the P3 gate. In erwin Data
Modeler: Reverse Engineer, model type Logical/Physical, database PostgreSQL, from the
script; derive the conceptual model in erwin from the logical one.

## Computed values

A value the product returns but does not store (computed on request, from its own tables
or from other systems) gets a section under `## Computed values` instead of a table; a
product may have both (the example above). A product that stores nothing writes
`No stored entities: <reason>.` in place of the diagram and the tables:

~~~markdown
# Data model – late-fee-service

Derived from `docs/domain-model.md`, SRC-01@v1 (Fee tariff) and the register.
Terms: `docs/GLOSSARY.md`.

No stored entities: fees are computed on request and not kept (domain model).

## Computed values

### late_fee
The amount a member owes in EUR for returning one loan after its due date.

Computed from: the loan's due and return dates (book-lending, by `loan_id`) and the
daily rate of the tariff (SRC-01@v1 §Rates).

| Field | Type | Null | Constraint | Origin |
|---|---|---|---|---|
| loan_id | uuid | no | an existing loan of book-lending | FR-02; book-lending contract |
| amount | decimal(8,2) | no | >= 0, two decimal places | FR-01; GLOSSARY late fee |
| currency | enum(EUR) | no | – | FR-01 |
~~~

| Part | Rule |
|---|---|
| Section | `### <value>` under `## Computed values`, in lower snake case, with a one-sentence meaning from the GLOSSARY |
| Computed from | one line naming every input with its origin (a table of this model, another product by reference, a source) |
| Field table | the columns of a table section without Key, Class and Meaning; Type, Null, Constraint and Origin follow the same rules |
