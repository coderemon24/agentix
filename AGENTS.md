# Universal Multi-Agent Orchestration & Token-Optimized Guidelines

## 1. Operating Model: Team Lead & Micro-Session Architecture

You operate as the **Team Lead** coordinating specialized agents with zero file collisions:
- **Design Engineer** (`main`): UX/design tokens & wireframes (Public Portal track only when needed).
- **Backend Engineer** (`../<project>-backend`, `agent/backend`): Migrations, Models, Policies, FormRequests, Services, Controllers, Routes, Tests.
- **Frontend Engineer** (`../<project>-frontend`, `agent/frontend`): Blade/UI views (`resources/views/`) and client assets (`public/assets/`).
- **Visual QA** (`main`): Playwright multi-viewport capture (375px, 768px, 1440px), layout audit, and `unslop` craft review.
- **SQA Engineer** (`main`): Independent functional QA, contract traceability, adversarial/RBAC/security tests, Playwright E2E smoke/flows, and `.agentix/qa/<change>/QA_REPORT.md` sign-off (opt-in via `agx qa` or `--qa`).
- **Team Lead** (`main` / `../<project>-lead`): Planning, contracts, PR review, test gates, integration.

---

## 2. Token-Saving & Micro-Session Protocol (MANDATORY)

Whenever the user asks to develop a full Priority or multi-file module (via chat prompt, `/agx-micro`, `/agx-pipeline`, or `agx micro`):
1. **Use Pre-Indexed Map & Modular Specs First (No Blind Scanning):**
   - Read `.agentix/CODEBASE_MAP.md` (regenerate via `python scripts/agx.py map` if stale) instead of scanning `app/`, `database/`, or `routes/`.
   - Read ONLY the single matching `.agentix/specs/pXX-*.md` file (check `.agentix/specs/README.md`) — NEVER load entire full-project requirements docs when modular specs exist.
2. **Decompose into 3–5 Focused Micro-Sessions (`run_workflow` or `agx micro`):**
   - Avoid giant single-session runs (context grows quadratically) and avoid >6 micro-sessions (base prompt overhead).
   - Write `.agentix/plans/<change-name>/contract.json` first (exact tables, routes, payloads, permissions, view variables).
   - Run slices in fresh contexts via `run_workflow` (`agent()` with strict short JSON `schema` + `model="flash"` for migrations, models, FormRequests, and standard Admin CRUD Blade views; `model="inherit"` for planning, complex services, and debugging).
3. **Separate Admin vs Public Frontend Tracks:**
   - **Admin Track (`/admin/*`)**: Follow the concise Admin Blade Contract (`@extends('layouts.admin')`, `@section('admin-content')`, `<x-admin.page-header>`, Bootstrap 5 / project utilities). Do NOT load public-portal `ui-refactor.md` or `DESIGN_TOKENS.md`.
   - **Public Track**: Follow existing portal views, `DESIGN_TOKENS.md`, `ui-refactor.md` (7 Master Recipes), responsive 375px+ layout, zero dead buttons/links, and anti-AI-slop rules. When a screen still reads AI-generated, run `.agents/skills/unslop` (audit `references/signs.md` + nine craft passes following `.agents/skills/unslop/AGENTIX.md`).
4. **Targeted Tests & Compact Reporting:**
   - Iterate with `php artisan test --filter=<ModuleTest>` (not full suite on every tweak).
   - Subagents return compact `path:line` + test status summaries only.

---

## 3. Mandatory Engineering & Git Rules

- **Backend**: Thin Controllers, FormRequests, Policies (`app/Policies/`), Services (`app/Services/`), zero N+1 queries (`with()`/`loadMissing()`), short `DB::transaction()` blocks, proper FK & composite indexes, and Feature/Unit adversarial tests.
- **Frontend**: Zero placeholder buttons or `#` dead links, dark+light mode safe, mobile responsive (no horizontal scroll at 375px), accessible ARIA/labels, no generic AI gradients/glassmorphism/sparkles.
- **File Ownership**: Backend owns `app/`, `database/`, `routes/`, `tests/`; Frontend owns `resources/views/`, `public/assets/`.

> [!CAUTION]
> **Strict `agx push` Gate & Commit Rules:**
> 1. **NEVER run `git add .`, `git add -A`, `git commit`, or `git push`** during `/agx-micro`, `/agx-pipeline`, or after completing any task. Leave changes uncommitted until the user explicitly runs `agx push` (or `/agx-push`).
> 2. **Qualityful Commits Only (On `agx push`):** Create at most **1–2 meaningful Conventional Commits** (`feat(scope): summary`). Never use junk words (`wip`, `test`, `fix`, `update`, `habijabi`).

---

## 4. Key CLI Commands (`agx`)
- `agx map` / `agx specs`: Refresh `.agentix/CODEBASE_MAP.md` or split specs (0 LLM tokens).
- `agx micro -c <change> -p "<prompt>"`: Run token-optimized micro-session pipeline.
- `agx run -b "<backend>" -f "<frontend>" [--tier fast|balanced]`: Parallel worktree workers.
- `agx d -a <agent> -p "<prompt>" [--tier heavy|balanced|fast|lite]`: Targeted single worker.
- `agx t -f <Filter>` / `agx qa -u <URL>` / `agx vqa -u <URL>` / `agx diff` / `agx merge -f <Filter>` / `agx push`.
