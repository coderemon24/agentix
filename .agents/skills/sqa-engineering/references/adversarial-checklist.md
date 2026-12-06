# Adversarial & Security QA Checklist

Run through applicable categories before signing off:

## 1. Input & Boundary Cases
- [ ] Missing required fields -> `422` (not `500`).
- [ ] Empty strings, whitespace-only strings, and oversized strings (> column max).
- [ ] Invalid data types (string for integer ID, negative numbers, malformed dates/emails).
- [ ] Non-existent foreign keys or deleted soft-deleted parent IDs -> clean `404`/`422`.
- [ ] Duplicate submission / unique constraint collision -> clean validation error, not unhandled SQL `Integrity constraint violation`.

## 2. Authentication, RBAC & Tenant Isolation
- [ ] Guest access to protected routes redirects to login (`302`) or returns `401`.
- [ ] Lower-privilege role accessing admin/privileged action returns `403`.
- [ ] Cross-user / cross-tenant IDOR (`GET/PUT/PATCH/DELETE /resource/{other_id}`) returns `403` or `404`.
- [ ] Mass-assignment check: passing `role=admin`, `is_active=1`, or `user_id=<other>` in payload is ignored or rejected.

## 3. Data Integrity & Query Safety
- [ ] Multi-step mutations are atomic (no partial DB state on failure).
- [ ] Empty list state renders cleanly without division-by-zero or null-property errors.
- [ ] Pagination/search/sort parameters with special characters (`'`, `%`, `_`, negative page) do not crash.

## 4. Browser & E2E Integrity
- [ ] Zero `console.error` or uncaught `pageerror` exceptions.
- [ ] Zero failed `5xx` XHR/fetch/document network responses.
- [ ] Zero actionable buttons/links pointing to `#` or `javascript:void(0)`.
- [ ] Form submission, redirect, and reload confirm persistence.
