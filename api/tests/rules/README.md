# Rule checks

Each `MUST` rule of the organisation's policies that applies to this backend has a test
here named with its ID (`test_GR_<DOM>_<NNN>_...`, ai-factory-core ADR-0016, ADR-0058). A
test checks the effective tool configuration or the behaviour, each with an invalid and a
valid case: for a rule a tool checks (ruff, import-linter), `fixtures/<ID>/invalid.py` must
fail it and `fixtures/<ID>/valid.py` must pass it; for a rule checked by behaviour (problem
responses, log entries, redaction, `.gitignore`, decimals, upstreams, security schemes), both
cases are in the test itself. A comment with the ID is not evidence. Do not weaken a test to make a change pass: change the code, or ask for an
exception through a product ADR.
