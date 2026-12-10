# Agentix (`agx`) — Complete Documentation

**Agentix (`agx`)** is a multi-agent orchestration CLI that lets AI coding agents build backend, frontend, and UI features in parallel without merge conflicts, wasted tokens, or messy project roots.

- **Zero file collisions:** Backend and Frontend work in separate Git worktrees (`../<project>-backend` and `../<project>-frontend`).
- **Token-optimized micro-sessions:** Uses a compact `.agentix/CODEBASE_MAP.md` and split priority specs instead of scanning whole repositories.
- **Built-in quality gates:** Enforces targeted tests, Playwright multi-viewport Visual QA, anti-AI-slop rules, and a strict `dev` → `main` release gate.

---

## 1. Installation & Workspace Setup

### Install the `agx` CLI Globally (Recommended)
```bash
npm install -g git+https://github.com/coderemon24/agentix.git
```
Once installed, `agx` works directly from **PowerShell**, **CMD**, **Git Bash**, **macOS**, and **Linux** terminals in any folder.

*(Prefer project-local install? Run `npm install -D git+https://github.com/coderemon24/agentix.git` and prefix commands with `npx agx ...`.)*

### Initialize Any Project
Inside your project folder, run:
```bash
agx init
```
This keeps your project root spotless by placing files into dedicated hidden folders:

```text
your-project/
├── AGENTS.md                         # Single universal AI entrypoint
├── .agents/                          # Agent roles, skills, templates, workflows
├── .agentix/                         # Everything Agentix needs in one place
│   ├── config.json                   # Project name & worktree paths
│   ├── CODEBASE_MAP.md               # Auto-generated project index
│   ├── docs/                         # DOCUMENTATION.md, ui-refactor.md, UI-Mandatory.md, etc.
│   ├── specs/                        # Split priority specs (`agx specs`)
│   ├── plans/                        # Micro-session contracts & slice plans
│   ├── qa/                           # SQA reports (QA_REPORT.md) & E2E smoke JSON
│   └── visual-qa/screenshots/        # Playwright captures (375px / 768px / 1440px)
├── .claude/CLAUDE.md                 # Claude Code rules
├── .cursor/rules/agentix.mdc         # Cursor rules
├── .windsurf/rules/agentix.md        # Windsurf rules
└── .github/copilot-instructions.md   # GitHub Copilot rules
```

> **Upgrading an older install?** If an existing project has old scattered files in its root (`USER_MANUAL.md`, `.orchestrator.json`, `.cursorrules`, `agx.cmd`, `scripts/agx.py`, `tests/visual-qa/`), run `agx tidy` to move everything cleanly into `.agentix/` and IDE dot-folders.

---

## 2. How the Workflow Works

```mermaid
flowchart TD
    A["1. Setup: agx init / agx sync"] --> B["2. Orient: agx map + agx specs"]
    B --> C["3. Plan: contract.json + 3-5 Micro-Slices"]
    C --> D["4a. Backend Worktree<br/>(../project-backend · agent/backend)"]
    C --> E["4b. Frontend Worktree<br/>(../project-frontend · agent/frontend)"]
    D --> F["5. Review & Test: agx diff + agx t -f Filter"]
    E --> F
    F --> G{"UI Changed?"}
    G -- Yes --> H["6. Visual QA: agx vqa -u URL<br/>(375px / 768px / 1440px + unslop)"]
    F --> Q{"Run SQA? (opt-in)"}
    Q -- "--qa / agx qa" --> S["6b. Functional SQA: agx qa<br/>(Contract, RBAC, E2E Smoke, QA_REPORT.md)"]
    Q -- Skip --> I["7. Save to dev: agx push"]
    G -- No --> I
    H --> I
    S --> I
    I --> J["8. Release Gate: agx merge -f Filter<br/>(Merges to main + runs tests + pushes)"]
```

### Step-by-Step Overview
1. **Orient (`agx map` / `agx specs`):** Generates a compact codebase index and splits large requirement files so agents never waste tokens scanning folders.
2. **Plan & Split:** The lead agent defines exact tables, routes, view variables, and 3–5 focused slices.
3. **Parallel Execution:** Backend and Frontend work in isolated Git worktrees simultaneously with zero overlap.
4. **Verify (`agx diff`, `agx t`, `agx vqa`):** Inspect diffs, run targeted tests, and capture mobile/tablet/desktop screenshots.
5. **Safe Git Release (`agx push` → `agx merge`):** Agents never auto-commit or push to `main`. You push reviewed changes to `dev` with `agx push`, then integrate and deploy to `main` with `agx merge`.

---

## 3. The 6 Specialized Agents

| Agent | Workspace & Branch | Owns | Prohibited |
| :--- | :--- | :--- | :--- |
| **`team-lead`** | Root / `../<project>-lead` (`orchestration/lead`) | Specs, contracts, PR review, merges | Does not bypass review or tests |
| **`design-engineer`** | Root (`main`) | Tokens, moodboards, wireframes | Never edits backend code or DB |
| **`backend-engineer`** | `../<project>-backend` (`agent/backend`) | `app/`, `database/`, `routes/`, `tests/` | Never edits `resources/views/` |
| **`frontend-engineer`** | `../<project>-frontend` (`agent/frontend`) | `resources/views/`, `public/assets/` | Never edits PHP models or DB |
| **`visual-qa`** | Root (`main`) | Playwright screenshots & UI audits | Never edits app business logic |
| **`sqa-engineer`** | Root (`main`) | Contract, RBAC/security, E2E smoke & `QA_REPORT.md` | Never edits production app/UI code |

---

## 4. Complete Command Reference

### A. Workspace & Setup

#### `agx init`
Sets up Agentix in the current project, creates the 3 agent branches and worktrees (`backend`, `frontend`, `lead`), writes `.agentix/config.json`, and builds an initial codebase map.
- `--scaffold` / `--no-scaffold`: Force or skip copying `.agents/`, `.agentix/docs/`, and IDE rules.
- `--no-root-agents`: Skip creating `AGENTS.md` in the project root.
- `--clean`: Automatically organize any legacy scattered Agentix files too.
```bash
agx init
```

#### `agx tidy` *(aliases: `agx organize`, `agx clean`)*
Cleans up legacy Agentix installs by moving scattered root docs, `.orchestrator.json`, `.cursorrules`, `.windsurfrules`, and `tests/visual-qa/` into `.agentix/` and IDE dot-folders, and removing redundant root launchers.
- `--dry-run`: Preview all moves and removals without changing any files.
```bash
agx tidy --dry-run
agx tidy
```

#### `agx status` *(alias: `agx st`)*
Shows online/missing status, active Git branch, worktree path, and clean/dirty file count for all 5 agent roles.
```bash
agx st
```

#### `agx sync`
Merges the latest `main` branch into `agent/backend`, `agent/frontend`, and `orchestration/lead` so all workers start from current code.
```bash
agx sync
```

---

### B. Context & Token Saving

#### `agx map`
Scans your project deterministically (uses **0 LLM tokens**) and writes a compact `.agentix/CODEBASE_MAP.md` listing database tables, models, policies, services, controllers, routes, and Blade components.
```bash
agx map
```

#### `agx specs`
Splits a large `*_REQUIREMENTS.md` or `REQUIREMENTS.md` file into small per-priority markdown files under `.agentix/specs/` with a `README.md` index.
- `--source <path>`: Specify a custom requirements markdown file path.
```bash
agx specs
agx specs --source docs/PROJECT_PRD.md
```

---

### C. Building Features & Running Agents

#### `agx micro`
Runs the **token-optimized autonomous micro-session pipeline**: syncs worktrees, refreshes `CODEBASE_MAP.md`, calls `team-lead` (`heavy` tier) to plan 3–5 wave slices, executes each slice in parallel/sequence with appropriate model tiers, runs targeted tests with an auto-fix pass if needed, and merges verified branches.
- `-c, --change <slug>` *(required)*: Kebab-case feature/change name.
- `-p, --prompt <text>` *(required)*: Requirement description.
- `-f, --filter <name>`: Test filter (e.g. `CategoryTest`).
- `-u, --visual-qa-url <url>`: Run Playwright Visual QA after integration.
- `--qa` / `--qa-url <url>`: Opt-in post-integration SQA Gate (`sqa-engineer` + E2E smoke).
- `--track <auto|admin|public>`: Choose Admin Blade track (lean Bootstrap/admin layout) or Public track (`ui-refactor.md` + `unslop`).
- `--spec <path>`: Explicit spec file path.
- `--skip-archive`: Skip archiving the OpenSpec change.
- `--push` / `--skip-push`: Push to `dev` automatically after completion (disabled by default for safety).
```bash
agx micro -c p03-categories -p "Build category CRUD and menu builder" -f CategoryTest --track admin
```

#### `agx pipeline` *(alias: `agx auto`)*
Runs the full end-to-end feature pipeline. By default it uses micro-session mode (`--micro`); pass `--classic` to run the legacy 2-worker (`backend-engineer` + `frontend-engineer`) parallel pipeline instead.
- Supports all `agx micro` flags, plus `--micro` (default) and `--classic`.
```bash
agx auto -c class-routine -p "Build timetable view with PDF export" -f RoutineTest -u http://127.0.0.1:8000/routine
```

#### `agx run-parallel` *(aliases: `agx run`, `agx parallel`)*
Launches `backend-engineer` and `frontend-engineer` simultaneously in their own isolated worktrees with separate prompts.
- `-b, --backend <prompt>` *(required)*: Task instructions for backend.
- `-f, --frontend <prompt>` *(required)*: Task instructions for frontend.
- `--tier <heavy|balanced|fast|lite>`: Optional model/effort preset.
```bash
agx run -b "Add ReportCardController and API tests" -f "Build report card Blade view" --tier balanced
```

#### `agx dispatch` *(alias: `agx d`)*
Sends a targeted task or bug-fix prompt to a single agent in its worktree.
- `-a, --agent <name>` *(required)*: `backend-engineer`, `frontend-engineer`, `team-lead`, `design-engineer`, `visual-qa`, or `sqa-engineer`.
- `-p, --prompt <text>` *(required)*: Prompt for the agent.
- `--tier <heavy|balanced|fast|lite>`: Model/effort preset.
- `--model <id>` / `--effort <low|medium|high>`: Explicit model or reasoning effort override.
- `--disable-slash-commands`: Skip slash-command expansion to reduce token overhead.
```bash
agx d -a frontend-engineer -p "Fix mobile horizontal overflow on /categories" --tier fast
```

#### Model Tiers Reference
| Tier | Model | Reasoning Effort | Best Used For |
| :--- | :--- | :--- | :--- |
| `heavy` | `gemini-4-hydrogen-high` | `high` | Architecture planning, complex specs |
| `balanced` | `gemini-4-hydrogen-medium` | `medium` | Services, controllers, debugging, tests |
| `fast` | `gemini-3.8-flash-high` | `medium` | Migrations, models, FormRequests, standard CRUD views |
| `lite` | `gemini-3.8-flash-medium` | `low` | Small edits and formatting fixes |

---

### D. Review, Testing & Visual QA

#### `agx review` *(alias: `agx diff`)*
Displays `git diff --stat` comparing `agent/backend` and `agent/frontend` against `main`.
```bash
agx diff
```

#### `agx test` *(alias: `agx t`)*
Runs the target project's test suite (`php artisan test`) or the Agentix self-test suite.
- `-f, --filter <name>`: Run only tests matching `<name>`.
- `--self`: Run Agentix's own unit and integration suite instead of project tests.
```bash
agx t -f ArticleTest
```

#### `agx self-test` *(alias: `agx selftest`)*
Runs Agentix's complete automated test suite (CLI parser, config, prompt enrichment, production export, workspace layout, Git worktrees, pipeline simulation, and Playwright screenshot capture).
```bash
agx self-test
```

#### `agx qa` *(alias: `agx sqa`)*
Runs independent **functional SQA** checks on demand: Playwright E2E smoke (HTTP status, `console.error`, uncaught `pageerror`, `5xx` responses, horizontal overflow, dead `#` links), targeted project tests, and/or dispatches `sqa-engineer` to write `.agentix/qa/<change>/QA_REPORT.md`.
- `-u, --url <url>`: Target URL for Playwright functional E2E smoke check.
- `--file <path>`: Local HTML file for Playwright functional smoke check.
- `-f, --filter <name>`: Run targeted project test filter.
- `-c, --change <slug>`: Dispatch `sqa-engineer` to audit the change against `contract.json`.
- `--strict`: Fail smoke check on dead `#` links as well.
```bash
agx qa -u http://127.0.0.1:8000/dashboard
agx qa -c p03-categories -u http://127.0.0.1:8000/admin/categories -f CategoryTest
```

#### `agx visual-qa` *(alias: `agx vqa`)*
Launches headless Playwright Chromium and captures full-page screenshots at **Desktop (`1440×900`)**, **Tablet (`768×1024`)**, and **Mobile (`375×667`)** breakpoints.
- `-u, --url <url>`: Live page URL to capture.
- `--file <path>`: Local HTML file to capture (defaults to built-in sample fixture if omitted).
- `-o, --output <dir>`: Output directory (defaults to `.agentix/visual-qa/screenshots/` in user projects).
```bash
agx vqa -u http://127.0.0.1:8000/news
```

---

### E. Release, Archive & Production Export

#### `agx archive`
Archives a completed OpenSpec change (`openspec archive <change> --yes`).
- `-c, --change <name>` *(required)*: Change slug to archive.
```bash
agx archive -c p03-categories
```

#### `agx push` *(alias: `agx p`)*
Stages, validates/generates Conventional Commits, and pushes **`backend-engineer`** (`agent/backend`) and **`frontend-engineer`** (`agent/frontend`) to their own branches on `origin` (plus any root workspace changes to `dev`).
- `[message]` or `-m, --message <msg>`: Optional Conventional Commit message (e.g. `feat(auth): add admin OTP reset flow`).
```bash
agx push -m "feat(categories): add nested category CRUD and tests"
```

#### `agx integrate` *(alias: `agx merge`)*
Switches to `main`, merges selected branches (or all branches via `agx merge all`) into `main`, runs the test gate, and pushes `main` to `origin/main` (when an `origin` remote is configured).
- `[branches...]` or `-b, --branches <branch>`: Specific branch names/aliases (`backend`, `frontend`, `lead`, `dev`, or any git branch like `feature/billing`) or `all` to merge all local branches into `main`. Omitting branch names merges the default Agentix branches (`agent/backend`, `agent/frontend`, `orchestration/lead`, `dev`).
- `-f, --filter <name>`: Filter test suite run during the integration gate.
```bash
agx merge all
agx merge backend frontend -f CategoryTest
agx merge feature/billing
```

#### `agx export` *(aliases: `agx bundle`, `agx pack`)*
Exports a clean production artifact (`.zip` or directory) inside `dist/` with **zero** Agentix, AI config, worktree, or test files included.
- `-o, --output <path>`: Custom output zip or directory path.
- `--dir`: Export as an uncompressed directory instead of a `.zip` archive.
```bash
agx export
agx export --dir -o ./build/release
```

---

## 5. Everyday Usage Examples

### Example 1: Autonomous Feature Build (`agx micro`)
```bash
agx micro -c invoice-billing \
  -p "Implement invoice generation, PDF export, and admin listing" \
  -f InvoiceTest \
  --track admin
```

### Example 2: Step-by-Step Controlled Flow
```bash
# 1. Sync worktrees and refresh codebase index
agx sync
agx map

# 2. Run backend & frontend engineers in parallel
agx run \
  -b "Create Invoice model, migration, Service, and Feature tests" \
  -f "Build admin invoice index and show Blade views"

# 3. Review diffs, run tests, and check Visual QA
agx diff
agx t -f InvoiceTest
agx vqa -u http://127.0.0.1:8000/admin/invoices

# 4. Commit & push to dev, then merge into main
agx push -m "feat(invoices): add invoice billing module and admin UI"
agx merge -f InvoiceTest
```

---

## 6. Design & Quality Gates (Public UI)

When building public-facing pages (`--track public`), Agentix enforces 6 quality gates and anti-AI-slop rules:
1. **Gates 1–4 (Design):** Discovery → Visual Direction → Design Tokens (`.agentix/docs/ui-refactor.md`) → Wireframes.
2. **Gate 5 (Code):** Zero N+1 queries, transactions, indexes, adversarial tests, zero dead `#` links, responsive down to `375px`.
3. **Gate 6 (Visual QA + `unslop`):** Playwright captures (`agx vqa`) + `.agents/skills/unslop` craft audit to eliminate generic purple/cyan gradients, floating glass cards, and decorative `✨` clutter.

---

## 7. Independent SQA Engineer Guide (`sqa-engineer`)

The **`sqa-engineer`** agent provides independent, adversarial verification after backend and frontend work are integrated. Unlike **`visual-qa`** (which inspects layout, typography, responsiveness, and anti-slop aesthetics), **`sqa-engineer`** verifies **functional correctness, contract compliance, RBAC/security, and end-to-end user flows**.

### A. Role Separation & File Boundaries
| Aspect | `visual-qa` | `sqa-engineer` |
| :--- | :--- | :--- |
| **Focus** | Aesthetics, 375/768/1440px reflow, WCAG contrast, `unslop` | Contract compliance, boundary/null inputs, RBAC/IDOR, HTTP/console errors, E2E flows |
| **Workspace** | Root (`main`) | Root (`main`) — verifies integrated code |
| **Outputs** | `DESIGN_REVIEW.md`, `VISUAL_QA_REPORT.md`, screenshots | `tests/Feature/Sqa*`, `tests/e2e/`, `.agentix/qa/<change>/QA_REPORT.md`, `smoke-report.json` |
| **Restrictions** | Never edits app business logic | **Never edits production code** (`app/`, `routes/`, `resources/views/`); logs defects for fixes |

### B. The 5-Phase Verification Workflow
Defined in `.agents/skills/sqa-engineering/SKILL.md`:
1. **Phase 1 — Contract Traceability:** Maps every route, permission, validation rule, and view variable in `.agentix/plans/<change>/contract.json` to test cases (`references/test-matrix-template.md`).
2. **Phase 2 — Adversarial & Boundary Testing:** Tests nulls, empty payloads, max lengths, invalid types, missing foreign keys, duplicate submissions, and empty-list states (`references/adversarial-checklist.md`).
3. **Phase 3 — Auth, RBAC & Security Checks:** Verifies unauthenticated rejections (`401`/`302`), role restrictions (`403`), cross-tenant/IDOR protection, and mass-assignment guards.
4. **Phase 4 — Playwright Functional E2E Smoke (`tests/qa/e2e-smoke.js`):** Launches headless Chromium across Desktop (`1440×900`) and Mobile (`375×667`) to assert HTTP status `< 400`, zero `console.error`, zero uncaught `pageerror`, zero `5xx` responses, zero horizontal overflow, and zero dead `#` links (with `--strict`).
5. **Phase 5 — Defect Triage & Go/No-Go Sign-Off:** Writes `.agentix/qa/<change>/QA_REPORT.md` (`references/qa-report-template.md`) with `P0`–`P3` severity ratings. Passing requires **0 `P0` (Blocker)** and **0 `P1` (Major)** defects.

### C. How to Run SQA (On-Demand / Opt-In)
SQA is intentionally **opt-in** so routine modules stay fast and token-efficient:

```bash
# 1. Run Playwright functional E2E smoke check on a live route or local HTML file
agx qa -u http://127.0.0.1:8000/dashboard
agx qa --file tests/visual-qa/fixtures/sample-page.html --strict

# 2. Run targeted unit/feature tests + Playwright smoke + full sqa-engineer QA_REPORT.md audit
agx qa -c p03-categories -u http://127.0.0.1:8000/admin/categories -f CategoryTest

# 3. Dispatch sqa-engineer directly with a custom audit prompt
agx d -a sqa-engineer -p "Audit invoice PDF permissions, IDOR isolation, and invalid status transitions" --tier balanced

# 4. Opt-in SQA Gate at the end of a micro-session or full pipeline
agx micro -c invoice-billing -p "Implement invoice CRUD" -f InvoiceTest --qa --qa-url http://127.0.0.1:8000/admin/invoices
```

> **In AI Chat (Antigravity / Claude Code / Cursor):** Simply ask to run SQA (or invoke `sqa-engineer` directly) and it will automatically follow `.agents/agents/sqa-engineer.md` and `.agents/skills/sqa-engineering/SKILL.md`.
