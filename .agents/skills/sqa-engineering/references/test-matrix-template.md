# Contract-to-Test Traceability Matrix Template

Use this structure in `.agentix/qa/<change>/TEST_MATRIX.md` (or inside `QA_REPORT.md`) to prove 100% contract coverage:

| ID | Requirement / Contract Item | Expected Behavior | Test Type | Result | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| TC-01 | `GET /admin/<resource>` | `200` for authorized role; `403` for unauthorized; `302/401` for guest | Feature / RBAC | PASS/FAIL | |
| TC-02 | `POST /admin/<resource>` (valid) | `201/302`, record persisted, flash/JSON matches contract | Feature / DB | PASS/FAIL | |
| TC-03 | `POST /admin/<resource>` (invalid) | `422` validation error, zero partial DB writes | Adversarial | PASS/FAIL | |
| TC-04 | Duplicate submit / IDOR check | Blocked cleanly (`403`/`409`/`422`), no `500` | Security | PASS/FAIL | |
| TC-05 | Browser E2E flow (`<route>`) | Zero `console.error`, zero `5xx`, zero dead `#` links | Playwright E2E | PASS/FAIL | |
