---
description: "Token-Optimized Autonomous Micro-Session Pipeline (CODEBASE_MAP -> Focused Spec -> Contract -> run_workflow Micro-Agents -> Targeted Test -> Map Refresh)"
---

# Autonomous Micro-Session Pipeline (`agx-micro`)

Use this workflow whenever the user requests developing a Priority or full module (e.g., `"Priority 3 develop kor"`, `"Categories module"`, or `/agx-micro`). It runs autonomously from a single user prompt while cutting token usage via bounded micro-sessions, model tiering, and pre-indexed specs.

---

## Step 1: Zero-Token Orientation (1 Turn)
1. Refresh and read **ONLY** `.agentix/CODEBASE_MAP.md` (run `python scripts/agx.py map` if missing or stale).
2. Read **ONLY** the single matching spec file in `.agentix/specs/` (check `.agentix/specs/README.md` if unsure; NEVER load the full requirements doc).
3. Determine UI track:
   - `admin`: `/admin/*` CRUD/CMS/settings modules (use Admin Blade Contract: `@extends('layouts.admin')`, `<x-admin.page-header>`, Bootstrap 5 / project utilities). Do NOT load `ui-refactor.md` or `DESIGN_TOKENS.md`.
   - `public`: public portal/landing pages (`home`, `category`, `single-post`, etc.) — follow existing portal views, `ui-refactor.md`, and `unslop` if needed.

## Step 2: Write Shared Contract (`.agentix/plans/<change-name>/contract.json`)
Write a compact `contract.json` specifying exact boundaries so child micro-sessions need zero exploratory searching:
- `tables` (exact column names, FKs, composite indexes)
- `models`, `policies`, `services`, `requests`, `controllers`
- `routes` (method, URI, route name) & navigation config item
- `view_vars` & `views` (exact view paths and variables)
- `slices` (3 to 5 focused micro-slices — avoid >5 slices to keep base prompt overhead low)

## Step 3: Execute Micro-Sessions via `run_workflow` (Autonomous & Fresh Context)
Use `run_workflow` (`phase`, `pipeline`, `parallel`, `agent`) so each slice runs in an isolated fresh context with a strict JSON `schema` (returning only `{files_changed, summary, passed}`):
1. **Slice 1 — Schema, Models, Policies & FormRequests** (`model="flash"`, `type_name="backend-engineer"`):
   - Reads ONLY `.agentix/plans/<change-name>/contract.json` + 1 reference migration/model if needed.
2. **Slice 2 — Services, Controllers, Routes & Nav** (`model="inherit"` or `"flash"` for simple CRUD, `type_name="backend-engineer"`):
   - Implements thin controllers, eager loading (`with()`), `DB::transaction()`, and navigation config entry.
3. **Slice 3 — Views / UI** (`model="flash"`, `type_name="frontend-engineer"`, runs in parallel with Slice 2 once Slice 1 finishes):
   - Admin track: `@extends('layouts.admin')`, `@section('admin-content')`, `<x-admin.*>`. Reads at most 1 existing admin view (optionally applies `.agents/skills/impeccable` `Operate` mode).
   - Public track: matches existing portal views, responsive 375px+, zero dead links, and routes through `.agents/skills/` (`impeccable`, `hallmark`, `design-taste-frontend`, `unslop`) as needed.
4. **Slice 4 — Targeted Tests & Auto-Fix** (`model="inherit"`, `type_name="backend-engineer"`):
   - Writes Feature & Unit tests, runs `php artisan test --filter=<ModuleTest>` (NEVER the whole suite during iteration), fixes any failures, and re-runs until green.

*(CLI alternative from terminal: `agx micro -c <change-name> -p "<prompt>"` executes the same planner + wave slices + targeted test gate across worktrees.)*

## Step 4: Final Verification & Map Refresh
1. Run `php artisan test --filter=<ModuleTest>` once after final edits (and optionally `agx vqa -u <url>` if UI verification is needed).
2. Run `python scripts/agx.py map` to update `.agentix/CODEBASE_MAP.md` for future tasks.
3. **Strict Git Gate**: NEVER run `git add`, `git commit`, or `git push` unless the user explicitly runs `agx push` / `/agx-push`.
