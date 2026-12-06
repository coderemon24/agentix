---
name: sqa-engineering
description: Independent Software Quality Assurance methodology for contract traceability, adversarial edge-case testing, RBAC/IDOR security checks, Playwright functional E2E smoke/flow verification, and Go/No-Go release reporting.
---

# SQA Engineering Skill

## Purpose
Provide a structured, repeatable, framework-aware QA verification workflow so `sqa-engineer` independently validates integrated features without duplicating `visual-qa` (visual/aesthetic/responsive audits) or `backend-engineer` (implementation unit tests).

## When to Use
- When explicitly invoked via `agx qa` or `agx d -a sqa-engineer -p "..."`.
- When `--qa` or `--qa-url` is passed to `agx micro` or `agx pipeline`.
- Before a major release or after integrating multi-slice backend + frontend changes.

## 5-Phase Verification Workflow

### Phase 1: Contract & Spec Traceability
1. Read `.agentix/CODEBASE_MAP.md`, the relevant `.agentix/specs/pXX-*.md` (if present), and `.agentix/plans/<change>/contract.json`.
2. Build a concise traceability matrix mapping every route, permission, validation rule, and acceptance criterion to test cases (see `references/test-matrix-template.md`).

### Phase 2: Adversarial & Boundary Testing
1. Review `references/adversarial-checklist.md`.
2. Write or run targeted tests covering:
   - Null/empty/whitespace inputs, boundary lengths, invalid types/formats.
   - Duplicate submissions / idempotency / missing foreign keys.
   - Pagination, search, sort, and empty-state queries (no `500` errors or unhandled exceptions).

### Phase 3: Auth, RBAC & Security Verification
1. Verify unauthenticated requests are rejected (`401` / `302` to login).
2. Verify unauthorized roles receive `403` (never `200` or `500`).
3. Verify IDOR / cross-tenant isolation (User A cannot read, update, or delete User B's resources).
4. Verify mass-assignment protection and absence of raw unescaped user input in rendered views.

### Phase 4: Functional E2E Browser Verification
1. Run the bundled functional smoke check against live or local pages:
   ```bash
   agx qa --url http://127.0.0.1:8000/<route>
   ```
   (Or `node tests/qa/e2e-smoke.js --url=<url>`.)
2. Verify:
   - HTTP status `< 400`
   - Zero `console.error` and zero uncaught `pageerror`
   - Zero `5xx` network responses
   - Zero dead `#` / `javascript:void(0)` actionable links
   - Real CRUD/form submission persists across page reload and displays expected validation/flash feedback.

### Phase 5: Defect Triage & Go/No-Go Sign-Off
1. Categorize every defect by severity:
   - **P0 (Blocker)**: Crash/500, data loss, auth bypass, IDOR, broken core flow.
   - **P1 (Major)**: Contract mismatch, failed validation, broken secondary flow, console/network error.
   - **P2 (Minor)**: Non-blocking edge case, unclear error copy.
   - **P3 (Suggestion)**: Improvement note.
2. Write `.agentix/qa/<change>/QA_REPORT.md` using `references/qa-report-template.md`.
3. **Gate Rule**: `PASS` requires **0 P0** and **0 P1** defects. Never modify `app/`, `routes/`, or `resources/views/` directly—hand defects back with exact `path:line` and repro steps.
