---
description: "Autonomous End-to-End Multi-Agent Feature Development (Token-Optimized Micro-Session Default)"
---

# Autonomous Feature Pipeline (`agx-pipeline`)

`/agx-pipeline` runs **token-optimized micro-sessions by default** (both in chat via `run_workflow` and in terminal via `agx auto` / `agx pipeline`).

## Steps

1. **Orientation (0-Token Map + Focused Spec):**
   - Read `.agentix/CODEBASE_MAP.md` (run `python scripts/agx.py map` if missing or stale).
   - Read **ONLY** the matching spec in `.agentix/specs/` (check `.agentix/specs/README.md`) — NEVER load the entire full requirements doc.
2. **Contract & Slices (`.agentix/plans/<change-name>/contract.json`):**
   - Define exact tables, columns/indexes, routes, permissions, view variables, and **3–5 focused slices**.
   - Detect UI track: `admin` (`/admin/*` using `@extends('layouts.admin')`, `<x-admin.page-header>`, Bootstrap 5 / project utilities; skip `ui-refactor.md`) vs `public` (apply `ui-refactor.md` + `unslop` craft pass when needed).
3. **Execute Micro-Sessions (Autonomous & Fresh Context):**
   - **In chat:** Run `run_workflow` (`phase`, `pipeline`, `parallel`, `agent`) with strict JSON `schema`, `model="flash"` for schema/models/FormRequests/Admin CRUD Blade views, and `model="inherit"` for services/controllers/tests/debugging.
   - **In terminal:** `agx pipeline -c <change-name> -p "<prompt>"` (or `agx auto ...`) runs micro-session mode automatically (pass `--classic` only if you want legacy 2-worker mode).
   - **Backend rules:** FormRequests, Policies, Services, zero N+1 (`with()`), `DB::transaction()`, composite indexes, adversarial tests.
   - **Frontend rules:** Zero dead buttons/links, responsive 375px+, dark+light safe, no AI slop. For public UI still reading AI-generated, run `.agents/skills/unslop/` following `.agents/skills/unslop/AGENTIX.md`.
4. **Targeted Tests, Visual QA & Integration:**
   - Iterate with `php artisan test --filter=<ModuleTest>` (fix failures with a targeted micro-session).
   - Run `agx vqa -u http://127.0.0.1:8000/<route>` only when UI changed; run the `unslop` signs audit (`references/signs.md`) on public UI.
   - *(Optional, opt-in)* Run `agx qa -c <change-name> -u http://127.0.0.1:8000/<route>` (or pass `--qa` / `--qa-url`) when you want independent `sqa-engineer` contract, RBAC/security, and E2E verification.
   - Merge worktree branches if used (`agx integrate -f <ModuleTest>`), archive OpenSpec (`openspec.cmd archive <change-name> --yes`), and refresh `python scripts/agx.py map`.
5. **Strict `agx push` Gate:**
   - NEVER run `git add`, `git commit`, or `git push` automatically. Wait for explicit `agx push` / `/agx-push`.
