---
paths:
  - "api/app/**"
  - "api/migrations/**"
  - "api/scripts/**"
  - "api/tests/**"
  - "contracts/**"
---
# Auth (generated from policies/auth/POLICY.md – do not edit)

- GR-AUTH-001 MUST: Application code calls another system only through a client of the upstream factory built for an entry of `contracts/upstreams.yaml`, never through its own HTTP client.

  ```python
  # Incorrect
  import requests
  rates = requests.get(f"{base}/rates", auth=("svc", password), timeout=5).json()
  # Correct
  from app.core import upstream
  rates = upstream.client("rates").get("/rates").json()
  ```

- GR-AUTH-002 MUST: An upstream uses `basic` or `api-key` authentication only when its entry says `in-idp: false`; an upstream registered in the identity provider uses an OIDC mode.

  ```yaml
  # Incorrect
  - name: billing
    mode: basic
    in-idp: true
  # Correct
  - name: billing
    mode: oidc-client-credentials
    in-idp: true
  ```

- GR-AUTH-003 MUST: No endpoint accepts Basic authentication or an API key; the API's security schemes are OIDC, OAuth2 or bearer only.

  ```python
  # Incorrect
  from fastapi.security import HTTPBasic
  # Correct
  from app.core.auth import current_principal
  ```
