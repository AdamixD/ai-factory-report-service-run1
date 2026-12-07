---
tags: [produkt, stack/fastapi]
created: 2026-11-28
status: koncepcja
stack: fastapi
repo: "TODO: github.com/<org>/ai-factory-report-service – po zgodzie użytkownika"
zależy-od: ["[[ai-factory-core]]"]
---
# ai-factory-report-service

## North Star (1–3 zdania)
Każdy produkt AI Factory dostaje gotowy, wersjonowany raport (PDF / CSV) przez jedno API, bez własnego kodu raportowania. Metryki: p95 czasu generacji, % żądań bez błędu, liczba konsumentów.

## Użytkownicy i problem
Konsumenci: [[ai-factory-formula-maker]] (karta receptury, deklaracja składu) i [[ai-factory-blade-maker]] (BOM maszynki, karta konfiguracji). Problem: dwa produkty potrzebują tych samych mechanizmów raportów.

## Zakres MVP
API raportów z szablonami per typ, uwierzytelnianie kluczami per konsument, kontrakt OpenAPI właściciela (consumer-pinned).

## Wymagania (szkic)
| ID | Requirement | MoSCoW | Phase | Acceptance criterion (EARS) | Status |
|---|---|---|---|---|---|
| FR-01 | `POST /v1/reports` z typem (`formula-sheet`, `bom`) i danymi | Must | F1 | WHEN a valid request arrives THE SYSTEM SHALL return 201 with report id | proposed |
| FR-02 | `GET /v1/reports/{id}` zwraca plik PDF lub CSV | Must | F1 | WHEN the report exists THE SYSTEM SHALL return the file with correct content type | proposed |
| FR-03 | Rejestr szablonów raportów (Jinja2 → PDF) | Must | F1 | WHEN a template version is published THE SYSTEM SHALL use it for new reports | proposed |
| FR-04 | Klucze API per konsument + limity | Must | F1 | IF the API key is missing or invalid THEN THE SYSTEM SHALL return 401 | proposed |
| FR-05 | Format XLSX | Could | F2 | WHEN format=xlsx THE SYSTEM SHALL return a valid XLSX | proposed |
| NFR-01 | Performance: generacja | Must | F1 | p95 < 3 s dla raportu ≤ 5 stron (test obciążeniowy) | proposed |
| NFR-02 | Observability: logi i trace | Must | F1 | każde żądanie ma trace id w logach JSON (guardrail logowania) | proposed |

## Kontrakty z innymi produktami
Właściciel kontraktu `openapi.yaml` (v1). Konsumenci generują klienta TS (`@hey-api/openapi-ts`) / Node i przypinają wersję. Zmiana łamiąca = nowy ADR + v2.

## Scenariusze pilotażu
| Krok | Etap procesu | Oczekiwany artefakt | Status |
|---|---|---|---|
| 1 | init (stack fastapi) | repo z CI | todo |
| 2 | grilling + rejestr FR / NFR | `docs/requirements/requirements.md` | todo |
| 3 | spec FR-01–FR-04 → plan → tasks → implement | PR #1 (kontrakt v1) | todo |
| 4 | CR-002 (async) | ADR + kontrakt v2 + PR | todo |
| 5 | konsumenci aktualizują klienta | PR w formula-maker i blade-maker | todo |

## Zmiany wymagań
| CR | Typ | Dotyczy | Uzasadnienie | Wpływ | Status |
|---|---|---|---|---|---|
| CR-001 | dodanie | nowy FR: webhook po zakończeniu raportu | konsumenci nie chcą odpytywać | kontrakt v1.1 (minor), tasks | planned |
| CR-002 | modyfikacja | FR-01 / FR-02 | duże raporty → generacja asynchroniczna (job + status) | kontrakt v2 (breaking), ADR, migracja konsumentów | planned |
| CR-003 | wycofanie | FR-05 (XLSX) | brak użycia, koszt utrzymania | FR-05 → deprecated, usunięcie kodu, testy | planned |

## Pytania do grillingu
- Czy raporty są przechowywane (retencja) czy generowane na żądanie? Gdzie (S3 / dysk)?
- Kto zarządza szablonami – zespół serwisu czy konsumenci?
- Wymagania co do podpisu / znaku wodnego PDF?
