# Agentix (agx) — Token-Optimized Multi-Agent System

Project governed by **Agentix** (`agx`) across isolated worktrees (`../<project>-backend`, `../<project>-frontend`, `../<project>-lead`) and `main`.

## Token-Saving Workflow (Default for All Modules)
1. Read `.agentix/CODEBASE_MAP.md` (refresh with `agx map`) instead of scanning folders.
2. Read ONLY the matching priority spec in `.agentix/specs/` (never load full multi-module requirements docs).
3. In chat, use `/agx-micro` (`run_workflow` with 3–5 fresh micro-sessions, `model="flash"` for schema/models/CRUD views, `model="inherit"` for planning/services/debugging). From CLI, use `agx micro -c <change> -p "<prompt>"`.
4. Admin modules extend `layouts.admin` (`@section('admin-content')`, `<x-admin.*>`, Bootstrap 5 / project utilities) — skip public-portal `ui-refactor.md` bloat (optionally apply `.agents/skills/impeccable` `Operate` mode).
5. Public & custom frontend UI modules use `.agents/skills/` (`impeccable`, `hallmark`, `design-taste-frontend`, and `unslop` via `.agents/skills/unslop/AGENTIX.md`) alongside `ui-refactor.md` + `DESIGN_TOKENS.md` — read only the needed skill on demand.

## Core `agx` Commands
- `agx map` | `agx specs`: Refresh codebase map / split priority specs (0 LLM tokens).
- `agx micro -c <change> -p "<prompt>"`: Autonomous tiered micro-session pipeline.
- `agx st` | `agx sync` | `agx run -b "..." -f "..." [--tier fast|balanced]` | `agx d -a <agent> -p "..." [--tier ...]`.
- `agx diff` | `agx t -f <filter>` | `agx vqa -u <url>` | `agx merge -f <filter>` | `agx p` (`agx push` ONLY when user explicitly asks).

## Strict Rules
- NEVER run `git add`, `git commit`, or `git push` unless user explicitly runs `agx push` / `/agx-push`.
- Backend: FormRequests, Policies, Services, zero N+1 (`with()`), `DB::transaction()`, composite indexes, adversarial tests.
- Frontend: Zero dead links/buttons, responsive at 375px+, no AI slop (rainbow gradients, heavy glassmorphism, `✨`).
