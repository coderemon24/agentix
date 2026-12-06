# QA Report: `<change-name>`

- **Date**: `<YYYY-MM-DD>`
- **Verdict**: `PASS` | `BLOCKED`
- **Target Scope**: `<routes / URLs / test filter>`
- **Defect Summary**: `P0: 0 | P1: 0 | P2: 0 | P3: 0`

## 1. Automated & E2E Checks Run
- `php artisan test --filter=<ModuleTest>` (or `pytest` / `npm test`): `<X passed, Y failed>`
- `agx qa --url <url>`: `<HTTP status, console errors, 5xx count, dead links>`

## 2. Contract Traceability Summary
| ID | Contract / Acceptance Item | Status | Evidence |
| :--- | :--- | :--- | :--- |
| TC-01 | `<item>` | `PASS` | `<test / route>` |

## 3. Defects Found
> Gate Rule: `PASS` requires `0 P0` and `0 P1` defects.

| ID | Severity | Component (`path:line`) | Reproduction Steps | Expected vs Actual |
| :--- | :--- | :--- | :--- | :--- |
| BUG-01 | `P1` | `app/...` | 1. ... | Expected X, got Y |

## 4. Sign-Off Notes
- Ready for `agx push`: `YES` | `NO`
