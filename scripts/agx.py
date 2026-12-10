"""
Agentix (agx) — Universal Multi-Agent Orchestrator
Coordinates specialized AI workers across isolated Git worktrees.
Supports autonomous single-command feature development pipeline and token-optimized micro-sessions.
Shorthand CLI syntax inspired by modern developer tooling.
"""

import argparse
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Paths & Dynamic Project Configuration
PACKAGE_DIR = Path(os.environ.get("AGENTIX_PACKAGE_ROOT") or Path(__file__).resolve().parent.parent).resolve()
BASE_DIR = Path(os.environ.get("AGENTIX_PROJECT_ROOT") or Path(__file__).resolve().parent.parent).resolve()
AGENTIX_DIR = BASE_DIR / ".agentix"
CONFIG_FILE = AGENTIX_DIR / "config.json"
LEGACY_CONFIG_FILE = BASE_DIR / ".orchestrator.json"
SPECS_DIR = AGENTIX_DIR / "specs"
PLANS_DIR = AGENTIX_DIR / "plans"
DOCS_DIR = AGENTIX_DIR / "docs"
VQA_DIR = AGENTIX_DIR / "visual-qa"
QA_DIR = AGENTIX_DIR / "qa"
CODEBASE_MAP_FILE = AGENTIX_DIR / "CODEBASE_MAP.md"

MODEL_TIERS = {
    "heavy": {"model": "gemini-4-hydrogen-high", "effort": "high"},
    "balanced": {"model": "gemini-4-hydrogen-medium", "effort": "medium"},
    "fast": {"model": "gemini-3.8-flash-high", "effort": "medium"},
    "lite": {"model": "gemini-3.8-flash-medium", "effort": "low"},
}


def resolve_model_settings(tier: str = "", model: str = "", effort: str = ""):
    """Resolve CLI model and effort flags from tier name or explicit overrides."""
    tier_cfg = MODEL_TIERS.get((tier or "").lower(), {})
    resolved_model = (model or "").strip() or tier_cfg.get("model", "")
    resolved_effort = (effort or "").strip() or tier_cfg.get("effort", "")
    return resolved_model, resolved_effort


def get_project_config():
    """Load or generate project configuration dynamically for any workspace."""
    project_slug = BASE_DIR.name
    config = {
        "project_name": project_slug.replace("-", " ").title(),
        "worktrees": {
            "lead": str(BASE_DIR.parent / f"{project_slug}-lead"),
            "backend": str(BASE_DIR.parent / f"{project_slug}-backend"),
            "frontend": str(BASE_DIR.parent / f"{project_slug}-frontend"),
        },
        "requirements_file": "",
        "forbidden_commit_terms": [],
    }

    # Backward compatibility: check if existing EduCore worktrees exist in this workspace
    legacy_backend = Path("C:/laragon/www/EduCore-backend")
    if legacy_backend.exists() and project_slug in ("laravel-school", "EduCore"):
        config["project_name"] = "EduCore"
        config["worktrees"] = {
            "lead": "C:/laragon/www/EduCore-lead",
            "backend": "C:/laragon/www/EduCore-backend",
            "frontend": "C:/laragon/www/EduCore-frontend",
        }

    # Load overrides from .agentix/config.json (or legacy .orchestrator.json)
    cfg_source = CONFIG_FILE if CONFIG_FILE.exists() else (BASE_DIR / ".orchestrator.json")
    if cfg_source.exists():
        try:
            with open(cfg_source, "r", encoding="utf-8") as f:
                user_cfg = json.load(f)
                if "project_name" in user_cfg:
                    config["project_name"] = user_cfg["project_name"]
                if "worktrees" in user_cfg:
                    config["worktrees"].update(user_cfg["worktrees"])
                if "requirements_file" in user_cfg:
                    config["requirements_file"] = user_cfg["requirements_file"]
                if isinstance(user_cfg.get("forbidden_commit_terms"), list):
                    config["forbidden_commit_terms"] = user_cfg["forbidden_commit_terms"]
        except Exception:
            pass

    return config


PROJECT_CFG = get_project_config()
PROJECT_NAME = PROJECT_CFG["project_name"]

WORKTREES = {
    "lead": Path(PROJECT_CFG["worktrees"]["lead"]),
    "backend": Path(PROJECT_CFG["worktrees"]["backend"]),
    "frontend": Path(PROJECT_CFG["worktrees"]["frontend"]),
    "main": BASE_DIR,
}

AGENTS = {
    "backend-engineer": {
        "role": "backend-engineer",
        "worktree": WORKTREES["backend"],
        "branch": "agent/backend",
    },
    "frontend-engineer": {
        "role": "frontend-engineer",
        "worktree": WORKTREES["frontend"],
        "branch": "agent/frontend",
    },
    "team-lead": {
        "role": "team-lead",
        "worktree": WORKTREES["lead"],
        "branch": "orchestration/lead",
    },
    "design-engineer": {
        "role": "design-engineer",
        "worktree": WORKTREES["main"],
        "branch": "main",
    },
    "visual-qa": {
        "role": "visual-qa",
        "worktree": WORKTREES["main"],
        "branch": "main",
    },
    "sqa-engineer": {
        "role": "sqa-engineer",
        "worktree": WORKTREES["main"],
        "branch": "main",
    },
}

# Command names for Windows compatibility
OPENSPEC_CMD = "openspec.cmd" if os.name == "nt" else "openspec"


def run_cmd(cmd, cwd=None, capture=True):
    """Run shell command synchronously."""
    res = subprocess.run(
        cmd,
        cwd=cwd or BASE_DIR,
        shell=True,
        capture_output=capture,
        text=True,
        encoding="utf-8",
        errors="replace"
    )
    return res


async def run_agent_task(
    agent_name: str,
    prompt: str,
    worktree_dir: Path,
    model: str = "",
    effort: str = "",
    tier: str = "",
    disable_slash_commands: bool = False,
    output_format: str = "",
    json_schema: str = "",
):
    """Run a single agent task using agy CLI asynchronously with optional model/effort tiering."""
    resolved_model, resolved_effort = resolve_model_settings(tier=tier, model=model, effort=effort)
    tier_note = f" [model={resolved_model or 'default'}, effort={resolved_effort or 'default'}]"
    print(f"\n[AGENTIX] >>> Launching '{agent_name}' in '{worktree_dir}'{tier_note}...")

    cmd = [
        "agy",
        "--agent", agent_name,
        "--mode", "auto",
        "--dangerously-skip-permissions",
    ]
    if resolved_model:
        cmd.extend(["--model", resolved_model])
    if resolved_effort:
        cmd.extend(["--effort", resolved_effort])
    if disable_slash_commands:
        cmd.append("--disable-slash-commands")
    if output_format:
        cmd.extend(["--output-format", output_format])
    if json_schema:
        cmd.extend(["--json-schema", json_schema])
    cmd.extend(["-p", prompt])

    process = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=str(worktree_dir),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )

    stdout, stderr = await process.communicate()
    out_text = stdout.decode("utf-8", errors="replace").strip()
    err_text = stderr.decode("utf-8", errors="replace").strip()

    status_icon = "SUCCESS" if process.returncode == 0 else "FAILED"
    print(f"[AGENTIX] <<< Agent '{agent_name}' finished [{status_icon}] (code: {process.returncode})")

    return {
        "agent": agent_name,
        "worktree": str(worktree_dir),
        "model": resolved_model,
        "effort": resolved_effort,
        "returncode": process.returncode,
        "stdout": out_text,
        "stderr": err_text,
    }


ROOT_DOCS_FILES = (
    "DOCUMENTATION.md",
    "CONVENTIONS.md",
    "UI-Mandatory.md",
    "ui-refactor.md",
    "gitcommit.md",
)

LEGACY_ROOT_DOCS_FILES = (
    "USER_MANUAL.md",
)

LEGACY_ROOT_RUNNERS = (
    "agx",
    "agx.cmd",
    "agentix",
    "agentix.cmd",
    "install.ps1",
    "install.sh",
)


def _copy_tree_clean(src: Path, dst: Path):
    """Copy a directory tree while skipping cache and OS metadata artifacts."""
    if not src.exists():
        return
    dst.mkdir(parents=True, exist_ok=True)
    skip_names = {"__pycache__", ".DS_Store", "Thumbs.db", "node_modules"}
    for item in src.iterdir():
        if item.name in skip_names or item.suffix == ".pyc":
            continue
        target = dst / item.name
        if item.is_dir():
            _copy_tree_clean(item, target)
        else:
            shutil.copy2(item, target)


def scaffold_workspace(include_root_agents: bool = True):
    """Install Agentix workspace files cleanly inside .agentix/, .agents/, and IDE folders."""
    agentix_dir = BASE_DIR / ".agentix"
    docs_dir = agentix_dir / "docs"
    vqa_dir = agentix_dir / "visual-qa"
    qa_dir = agentix_dir / "qa"
    docs_dir.mkdir(parents=True, exist_ok=True)
    vqa_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    # Keep local machine paths and screenshots out of git by default
    agx_gitignore = agentix_dir / ".gitignore"
    if not agx_gitignore.exists():
        agx_gitignore.write_text(
            "config.json\nvisual-qa/screenshots/\nqa/*/traces/\n__pycache__/\n*.pyc\n",
            encoding="utf-8",
        )

    # 1. Copy .agents/ (agents, skills, templates, workflows)
    pkg_agents = PACKAGE_DIR / ".agents"
    if pkg_agents.exists() and pkg_agents.resolve() != (BASE_DIR / ".agents").resolve():
        _copy_tree_clean(pkg_agents, BASE_DIR / ".agents")
        print("  [OK] Synced '.agents/' (agents, skills, templates, workflows).")

    # 2. Copy reference docs into .agentix/docs/ (zero root clutter)
    copied_docs = 0
    for doc_name in ROOT_DOCS_FILES:
        src_doc = PACKAGE_DIR / doc_name
        if src_doc.exists():
            shutil.copy2(src_doc, docs_dir / doc_name)
            copied_docs += 1
    if copied_docs:
        print(f"  [OK] Installed {copied_docs} reference doc(s) in '.agentix/docs/'.")

    # 3. Organized IDE rules inside dot-folders
    claude_src = PACKAGE_DIR / "CLAUDE.md"
    if claude_src.exists():
        claude_dir = BASE_DIR / ".claude"
        claude_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(claude_src, claude_dir / "CLAUDE.md")

    cursor_src = PACKAGE_DIR / ".cursor" / "rules" / "agentix.mdc"
    if cursor_src.exists():
        cursor_dir = BASE_DIR / ".cursor" / "rules"
        cursor_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(cursor_src, cursor_dir / "agentix.mdc")

    windsurf_src = PACKAGE_DIR / ".windsurfrules"
    if windsurf_src.exists():
        windsurf_dir = BASE_DIR / ".windsurf" / "rules"
        windsurf_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(windsurf_src, windsurf_dir / "agentix.md")

    copilot_src = PACKAGE_DIR / ".github" / "copilot-instructions.md"
    if copilot_src.exists():
        gh_dir = BASE_DIR / ".github"
        gh_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(copilot_src, gh_dir / "copilot-instructions.md")

    print("  [OK] Configured IDE rules in '.claude/', '.cursor/', '.windsurf/', '.github/'.")

    # 4. Single clean AGENTS.md entrypoint at root
    if include_root_agents:
        agents_md_src = PACKAGE_DIR / "AGENTS.md"
        agents_md_dst = BASE_DIR / "AGENTS.md"
        if agents_md_src.exists() and agents_md_src.resolve() != agents_md_dst.resolve():
            shutil.copy2(agents_md_src, agents_md_dst)
            print("  [OK] Installed root entrypoint 'AGENTS.md'.")


def tidy_workspace(dry_run: bool = False):
    """Organize legacy scattered root Agentix files into .agentix/ and IDE dot-folders."""
    is_source_repo = (BASE_DIR / "bin" / "agx.js").exists() and (BASE_DIR / "tests" / "run_all_tests.py").exists()
    if is_source_repo:
        print("[AGENTIX] Refusing to tidy the Agentix source repository itself.")
        return False

    print("=" * 70)
    print(f"  Agentix (agx): Organizing Workspace Files for {PROJECT_NAME}")
    print("=" * 70)

    agentix_dir = BASE_DIR / ".agentix"
    docs_dir = agentix_dir / "docs"
    vqa_dir = agentix_dir / "visual-qa"
    actions = []

    def _move_file(src: Path, dst: Path):
        if not src.exists():
            return
        actions.append(f"MOVE {src.relative_to(BASE_DIR)} -> {dst.relative_to(BASE_DIR)}")
        if not dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():
                src.unlink()
            else:
                shutil.move(str(src), str(dst))

    def _remove_file(src: Path):
        if not src.exists():
            return
        actions.append(f"REMOVE {src.relative_to(BASE_DIR)}")
        if not dry_run:
            src.unlink()

    # 1. Legacy .orchestrator.json -> .agentix/config.json
    _move_file(BASE_DIR / ".orchestrator.json", agentix_dir / "config.json")

    # 2. Scattered root docs -> .agentix/docs/
    for doc_name in (*ROOT_DOCS_FILES, *LEGACY_ROOT_DOCS_FILES):
        _move_file(BASE_DIR / doc_name, docs_dir / doc_name)

    # 3. Root dotfiles -> IDE folders
    _move_file(BASE_DIR / "CLAUDE.md", BASE_DIR / ".claude" / "CLAUDE.md")
    _move_file(BASE_DIR / ".windsurfrules", BASE_DIR / ".windsurf" / "rules" / "agentix.md")
    if (BASE_DIR / ".cursor" / "rules" / "agentix.mdc").exists():
        _remove_file(BASE_DIR / ".cursorrules")
    else:
        _move_file(BASE_DIR / ".cursorrules", BASE_DIR / ".cursor" / "rules" / "agentix.mdc")

    # 4. Redundant root CLI launchers & installers (now served by npm global/local agx)
    for runner in LEGACY_ROOT_RUNNERS:
        _remove_file(BASE_DIR / runner)

    # 5. Legacy scripts/agx.py & orchestrator.py (keep user scripts/ dir if other files exist)
    for script_name in ("agx.py", "orchestrator.py"):
        _remove_file(BASE_DIR / "scripts" / script_name)
    legacy_scripts_dir = BASE_DIR / "scripts"
    if not dry_run and legacy_scripts_dir.exists():
        pycache = legacy_scripts_dir / "__pycache__"
        if pycache.exists():
            shutil.rmtree(pycache, ignore_errors=True)
        if not any(legacy_scripts_dir.iterdir()):
            legacy_scripts_dir.rmdir()

    # 6. Legacy tests/visual-qa -> .agentix/visual-qa
    legacy_vqa = BASE_DIR / "tests" / "visual-qa"
    if legacy_vqa.exists():
        legacy_shots = legacy_vqa / "screenshots"
        if legacy_shots.exists():
            actions.append("MOVE tests/visual-qa/screenshots -> .agentix/visual-qa/screenshots")
            if not dry_run:
                vqa_dir.mkdir(parents=True, exist_ok=True)
                target_shots = vqa_dir / "screenshots"
                if target_shots.exists():
                    shutil.copytree(legacy_shots, target_shots, dirs_exist_ok=True)
                    shutil.rmtree(legacy_shots, ignore_errors=True)
                else:
                    shutil.move(str(legacy_shots), str(target_shots))
        actions.append("REMOVE tests/visual-qa/")
        if not dry_run:
            shutil.rmtree(legacy_vqa, ignore_errors=True)
            tests_dir = BASE_DIR / "tests"
            if tests_dir.exists() and not any(tests_dir.iterdir()):
                tests_dir.rmdir()

    if not actions:
        print("  [OK] Workspace is already clean and organized!")
    else:
        prefix = "[DRY-RUN] " if dry_run else ""
        for act in actions:
            print(f"  {prefix}{act}")
        print(f"\n  [SUCCESS] {len(actions)} item(s) {'would be organized' if dry_run else 'organized cleanly into .agentix/ and IDE folders'}.")
    print("=" * 70)
    return True


def init_orchestration(scaffold: bool = False, include_root_agents: bool = True, clean: bool = False):
    """Initialize Agentix workspace files, git worktrees, branches, and configuration."""
    print("=" * 70)
    print(f"  Agentix (agx): Initializing Workspace for {PROJECT_NAME}")
    print("=" * 70)

    if scaffold and PACKAGE_DIR != BASE_DIR:
        scaffold_workspace(include_root_agents=include_root_agents)

    if clean:
        tidy_workspace(dry_run=False)

    # 1. Ensure git repo exists
    if not (BASE_DIR / ".git").exists():
        print("[AGENTIX] Initializing git repository...")
        run_cmd("git init", cwd=BASE_DIR)
        run_cmd('git commit --allow-empty -m "chore: initial repository setup"', cwd=BASE_DIR)

    # 2. Setup branches and worktrees
    for role, wt in [
        ("backend", WORKTREES["backend"]),
        ("frontend", WORKTREES["frontend"]),
        ("lead", WORKTREES["lead"])
    ]:
        agent_key = f"{role}-engineer" if f"{role}-engineer" in AGENTS else "team-lead"
        branch = AGENTS[agent_key]["branch"]
        if wt.exists():
            print(f"  [EXISTS] Worktree for {role.upper()} already present at: {wt}")
        else:
            print(f"  [SETUP] Creating branch '{branch}' and worktree at: {wt}...")
            b_check = run_cmd(f"git rev-parse --verify {branch}", cwd=BASE_DIR)
            if b_check.returncode != 0:
                run_cmd(f"git branch {branch}", cwd=BASE_DIR)
            wt.parent.mkdir(parents=True, exist_ok=True)
            res = run_cmd(f'git worktree add "{wt}" {branch}', cwd=BASE_DIR)
            if res.returncode == 0:
                print(f"     [OK] Worktree created at {wt}")
            else:
                print(f"     [FAIL] Could not create worktree: {res.stderr or res.stdout}")

    # 3. Create configuration if not present
    if not CONFIG_FILE.exists():
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        default_cfg = {
            "project_name": PROJECT_NAME,
            "worktrees": {
                "lead": str(WORKTREES["lead"]),
                "backend": str(WORKTREES["backend"]),
                "frontend": str(WORKTREES["frontend"]),
            }
        }
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(default_cfg, f, indent=2)
        print(f"  [CONFIG] Created '{_rel_display(CONFIG_FILE)}' configuration file.")

    # 4. Generate initial codebase map if application directories exist
    if any((BASE_DIR / d).exists() for d in ("app", "database", "resources", "routes")):
        generate_codebase_map()

    print("=" * 70)
    print("  Initialization Complete! Run 'agx status' (or 'agx st') to verify.")
    print("=" * 70)


def show_status():
    """Display status of all agent worktrees and branches."""
    print("=" * 70)
    print(f"  Agentix (agx) Multi-Agent Team Status: {PROJECT_NAME}")
    print("=" * 70)
    for role, cfg in AGENTS.items():
        wt = cfg["worktree"]
        exists = wt.exists()
        branch = "Unknown"
        git_clean = "N/A"

        if exists:
            b_res = run_cmd("git rev-parse --abbrev-ref HEAD", cwd=wt)
            if b_res.returncode == 0:
                branch = b_res.stdout.strip()
            s_res = run_cmd("git status -s", cwd=wt)
            if s_res.returncode == 0:
                diff_count = len([line for line in s_res.stdout.splitlines() if line.strip()])
                git_clean = f"Clean ({diff_count} changes)" if diff_count == 0 else f"DIRTY ({diff_count} changes)"

        status_line = f"[{'ONLINE' if exists else 'MISSING'}] {role.upper()}"
        print(f"{status_line:<25} Branch: {branch:<20} Worktree: {wt}")
        print(f"   Git Status: {git_clean}")
    print("=" * 70)


def sync_worktrees():
    """Synchronize all worktrees with main branch."""
    print(f"[AGENTIX] Synchronizing all worktrees with 'main'...")
    for role, cfg in AGENTS.items():
        wt = cfg["worktree"]
        if wt.exists() and role in ("backend-engineer", "frontend-engineer", "team-lead"):
            print(f"  -> Merging 'main' into {cfg['branch']} in {wt}...")
            res = run_cmd("git merge main --no-edit", cwd=wt)
            if res.returncode == 0:
                print(f"     [OK] {cfg['branch']} up to date.")
            else:
                print(f"     [FAIL] Merge issue in {cfg['branch']}: {res.stderr or res.stdout}")
    print("[AGENTIX] Synchronization complete.\n")


def run_tests(filter_pattern=None, self_test=False):
    """Run automated test suite or self-test orchestrator suite."""
    if self_test:
        test_runner = BASE_DIR / "tests" / "run_all_tests.py"
        if not test_runner.exists():
            test_runner = PACKAGE_DIR / "tests" / "run_all_tests.py"
        cmd = f'python "{test_runner}"'
        print(f"[AGENTIX] Executing orchestrator self-test suite: {cmd}")
        res = run_cmd(cmd, cwd=test_runner.parent.parent, capture=False)
        return res.returncode

    artisan = BASE_DIR / "artisan"
    if not artisan.is_file():
        print(f"[INFO] Laravel test suite skipped: no artisan entrypoint at {artisan}.")
        return 0

    filter_arg = f"--filter={filter_pattern}" if filter_pattern else ""
    cmd = f"php artisan test {filter_arg}"
    print(f"[AGENTIX] Executing test suite: {cmd}")
    res = run_cmd(cmd, cwd=BASE_DIR, capture=False)
    return res.returncode


def run_visual_qa(url: str = "", file_path: str = "", output_dir: str = ""):
    """Execute Playwright multi-viewport automated screenshot capture."""
    print("=" * 70)
    print("  Agentix: Executing Playwright Multi-Viewport Visual QA (agx vqa)")
    print("=" * 70)
    candidates = [
        BASE_DIR / "tests" / "visual-qa" / "capture-screenshots.js",
        BASE_DIR / ".agentix" / "visual-qa" / "capture-screenshots.js",
        PACKAGE_DIR / "tests" / "visual-qa" / "capture-screenshots.js",
    ]
    script_path = next((p for p in candidates if p.exists()), candidates[0])
    if not script_path.exists():
        print(f"[ERROR] Visual QA script not found at {script_path}")
        return 1

    args = []
    if url:
        args.append(f"--url={url}")
    elif file_path:
        args.append(f"--file={file_path}")
    else:
        fixture_candidates = [
            BASE_DIR / "tests" / "visual-qa" / "fixtures" / "sample-page.html",
            PACKAGE_DIR / "tests" / "visual-qa" / "fixtures" / "sample-page.html",
        ]
        sample_fixture = next((p for p in fixture_candidates if p.exists()), fixture_candidates[0])
        args.append(f"--file={sample_fixture}")

    resolved_output = output_dir
    if not resolved_output and BASE_DIR != PACKAGE_DIR:
        resolved_output = str(BASE_DIR / ".agentix" / "visual-qa" / "screenshots")
    if resolved_output:
        args.append(f"--output={resolved_output}")

    cmd = f"node \"{script_path}\" " + " ".join(args)
    print(f"[AGENTIX] Running: {cmd}")
    res = run_cmd(cmd, cwd=BASE_DIR, capture=False)
    return res.returncode


def run_sqa_smoke(url: str = "", file_path: str = "", output_dir: str = "", strict: bool = False):
    """Execute Playwright functional E2E smoke check (HTTP status, console errors, 5xx, overflow, dead links)."""
    print("=" * 70)
    print("  Agentix: Executing Functional E2E Smoke Check (agx qa)")
    print("=" * 70)
    candidates = [
        BASE_DIR / "tests" / "qa" / "e2e-smoke.js",
        BASE_DIR / ".agentix" / "qa" / "e2e-smoke.js",
        PACKAGE_DIR / "tests" / "qa" / "e2e-smoke.js",
    ]
    script_path = next((p for p in candidates if p.exists()), candidates[0])
    if not script_path.exists():
        print(f"[ERROR] SQA smoke script not found at {script_path}")
        return 1

    args = []
    if url:
        args.append(f"--url={url}")
    elif file_path:
        args.append(f"--file={file_path}")
    else:
        fixture_candidates = [
            BASE_DIR / "tests" / "visual-qa" / "fixtures" / "sample-page.html",
            PACKAGE_DIR / "tests" / "visual-qa" / "fixtures" / "sample-page.html",
        ]
        sample_fixture = next((p for p in fixture_candidates if p.exists()), fixture_candidates[0])
        args.append(f"--file={sample_fixture}")

    resolved_output = output_dir
    if not resolved_output and BASE_DIR != PACKAGE_DIR:
        resolved_output = str(BASE_DIR / ".agentix" / "qa" / "smoke")
    if resolved_output:
        args.append(f"--output={resolved_output}")
    if strict:
        args.append("--strict")

    cmd = f"node \"{script_path}\" " + " ".join(args)
    print(f"[AGENTIX] Running: {cmd}")
    res = run_cmd(cmd, cwd=BASE_DIR, capture=False)
    return res.returncode


async def run_sqa_gate(change_name: str = "", url: str = "", test_filter: str = "", tier: str = "balanced"):
    """Dispatch sqa-engineer for independent contract, security/RBAC, and E2E verification."""
    slug = change_name or "manual-qa"
    report_path = f".agentix/qa/{slug}/QA_REPORT.md"
    contract_hint = f".agentix/plans/{change_name}/slices.json" if change_name else ".agentix/CODEBASE_MAP.md"
    url_hint = f"Target URL for Playwright E2E/smoke: {url}" if url else "No live URL provided; focus on feature/API/RBAC/adversarial tests."
    filter_hint = f"Targeted test filter: `{test_filter}`" if test_filter else "Run relevant targeted test suite."

    prompt = (
        f"[SQA GATE: {slug}]\n"
        f"Read `.agents/skills/sqa-engineering/SKILL.md`, `.agentix/CODEBASE_MAP.md`, and `{contract_hint}`.\n"
        f"{url_hint}\n{filter_hint}\n"
        f"Verify contract compliance, boundary/negative inputs, auth/RBAC/IDOR checks, and write `{report_path}`.\n"
        "NEVER modify production `app/`, `routes/`, or `resources/views/` code, and NEVER run git add/commit/push."
    )
    return await run_agent_task(
        "sqa-engineer",
        prompt,
        AGENTS["sqa-engineer"]["worktree"],
        tier=tier,
        disable_slash_commands=True,
    )


def review_diffs():
    """Review worker diffs against main."""
    print("=" * 70)
    print("  Agentix: Reviewing Worker Diffs vs 'main' (agx review)")
    print("=" * 70)
    print("=== Diff: agent/backend vs main ===")
    b_diff = run_cmd("git diff main..agent/backend --stat")
    print(b_diff.stdout.strip() or "No differences.")

    print("\n=== Diff: agent/frontend vs main ===")
    f_diff = run_cmd("git diff main..agent/frontend --stat")
    print(f_diff.stdout.strip() or "No differences.")
    print("=" * 70)


def _parse_merge_branch_args(branches):
    """Flatten branch arguments and split comma-separated branch lists."""
    if not branches:
        return []
    if isinstance(branches, str):
        branches = [branches]
    tokens = []
    for item in branches:
        if not item:
            continue
        for part in str(item).split(","):
            cleaned = part.strip()
            if cleaned:
                tokens.append(cleaned)
    return tokens


def _resolve_merge_targets(branches=None):
    """Resolve requested branch names/aliases (or 'all') into (branch, label, scope) tuples."""
    backend_branch = AGENTS.get("backend-engineer", {}).get("branch", "agent/backend")
    frontend_branch = AGENTS.get("frontend-engineer", {}).get("branch", "agent/frontend")
    lead_branch = AGENTS.get("team-lead", {}).get("branch", "orchestration/lead")

    canonical = [
        (backend_branch, "Backend", "backend"),
        (frontend_branch, "Frontend", "frontend"),
        (lead_branch, "Lead", "lead"),
        ("dev", "dev", "release"),
    ]
    alias_map = {
        "backend": backend_branch,
        "backend-engineer": backend_branch,
        backend_branch.lower(): backend_branch,
        "frontend": frontend_branch,
        "frontend-engineer": frontend_branch,
        frontend_branch.lower(): frontend_branch,
        "lead": lead_branch,
        "team-lead": lead_branch,
        lead_branch.lower(): lead_branch,
        "dev": "dev",
    }
    meta_map = {branch: (label, scope) for branch, label, scope in canonical}

    refs_res = run_cmd("git for-each-ref --format=%(refname:short) refs/heads", cwd=BASE_DIR)
    local_branches = [line.strip() for line in refs_res.stdout.splitlines() if line.strip()]
    local_set = set(local_branches)

    tokens = _parse_merge_branch_args(branches)
    if not tokens:
        return [(b, label, scope) for b, label, scope in canonical if b in local_set], None

    has_all = any(t.lower() == "all" for t in tokens)
    resolved_names = []
    seen = set()

    def _add_target(name: str):
        if name not in seen:
            seen.add(name)
            resolved_names.append(name)

    if has_all:
        for b, _, _ in canonical:
            if b in local_set:
                _add_target(b)
        for b in sorted(local_branches):
            if b != "main":
                _add_target(b)

    for token in tokens:
        if token.lower() == "all":
            continue
        if any(ch in token for ch in ('"', "'", "\n", "\r")) or any(ch.isspace() for ch in token):
            return [], f"Invalid branch name '{token}'."
        candidate = alias_map.get(token.lower(), token)
        if candidate == "main":
            return [], "Cannot merge 'main' into itself. Specify source branch(es) or 'all'."
        is_local = candidate in local_set
        is_remote = (
            candidate.startswith("origin/")
            and run_cmd(f'git show-ref --verify --quiet "refs/remotes/{candidate}"', cwd=BASE_DIR).returncode == 0
        )
        if not is_local and not is_remote:
            available = ", ".join(b for b in local_branches if b != "main") or "(none)"
            return [], (
                f"Branch '{token}' (resolved: '{candidate}') does not exist locally. "
                f"Available source branches: {available}"
            )
        _add_target(candidate)

    targets = [
        (branch, *meta_map.get(branch, (branch, "merge")))
        for branch in resolved_names
    ]
    return targets, None


def integrate_branches(test_filter="", branches=None):
    """Integrate selected or all branches into main, run tests, and push main if origin exists."""
    print("=" * 70)
    print("  Agentix: Integrating & Deploying to main (agx merge)")
    print("=" * 70)

    ignored_untracked = {"?? .orchestrator.json", "?? .agentix/", "?? .agentix/config.json"}
    dirty_lines = [
        line for line in run_cmd("git status --porcelain", cwd=BASE_DIR).stdout.splitlines()
        if line.strip() and line.strip() not in ignored_untracked
    ]
    if dirty_lines:
        print("[ERROR] Working tree has uncommitted changes. Run 'agx push' first to commit them.")
        return False

    targets, err = _resolve_merge_targets(branches)
    if err:
        print(f"[ERROR] {err}")
        return False

    cur_branch = run_cmd("git branch --show-current", cwd=BASE_DIR).stdout.strip()
    if cur_branch != "main":
        print(f"Switching from '{cur_branch}' to 'main'...")
        co_res = run_cmd("git checkout main", cwd=BASE_DIR)
        if co_res.returncode != 0:
            print(f"[ERROR] Could not switch to main:\n{co_res.stderr or co_res.stdout}")
            return False

    if targets:
        print("Target branches to integrate into 'main': " + ", ".join(b for b, _, _ in targets))
    else:
        print("  [INFO] No source branches found to merge into 'main'.")

    start_commit = run_cmd("git rev-parse HEAD", cwd=BASE_DIR).stdout.strip()
    merged_any = False

    for branch, label, scope in targets:
        ahead = int(run_cmd(f'git rev-list --count "main..{branch}"', cwd=BASE_DIR).stdout.strip() or "0")
        if ahead > 0:
            print(f"Merging {branch} ({ahead} commit(s)) into main...")
            if branch == "dev":
                commit_msg = "chore(release): merge reviewed dev changes into main"
            elif scope in ("backend", "frontend", "lead"):
                commit_msg = f"feat({scope}): integrate verified {scope} changes"
            else:
                commit_msg = f"feat(merge): integrate verified branch {branch} into main"

            res = run_cmd(f'git merge "{branch}" -m "{commit_msg}" --no-ff', cwd=BASE_DIR)
            if res.returncode != 0:
                run_cmd("git merge --abort", cwd=BASE_DIR)
                if merged_any:
                    run_cmd(f"git reset --hard {start_commit}", cwd=BASE_DIR)
                print(f"[ERROR] {label} merge failed:\n{res.stderr or res.stdout}")
                return False
            merged_any = True
            print(f"  [OK] {label} merged successfully.")
        else:
            print(f"  [INFO] Branch '{branch}' has no new commits ahead of main.")

    print("\nRunning automated test suite gate...")
    t_code = run_tests(test_filter)
    if t_code != 0:
        print("[WARNING] Tests failed during integration check. Aborting push to origin/main.")
        return False
    print("[SUCCESS] All integration tests passed.")

    has_origin = run_cmd("git remote get-url origin", cwd=BASE_DIR).returncode == 0
    if not has_origin:
        print("\n[INFO] No 'origin' remote configured; skipping push to origin/main.")
        return True

    print("\nPushing 'main' to origin/main...")
    p_res = run_cmd("git push -u origin main", cwd=BASE_DIR)
    if p_res.returncode == 0:
        print("[SUCCESS] 'main' pushed to origin/main.")
        return True
    else:
        print(f"[ERROR] Push to origin/main failed:\n{p_res.stderr or p_res.stdout}")
        return False


def archive_change(change_name: str):
    """Archive an OpenSpec change."""
    print(f"[AGENTIX] Archiving OpenSpec change '{change_name}'...")
    res = run_cmd(f"{OPENSPEC_CMD} archive {change_name} --yes", cwd=BASE_DIR)
    if res.returncode == 0:
        print(f"  [OK] OpenSpec change '{change_name}' archived successfully.")
        return True
    else:
        print(f"  [FAIL] Could not archive change: {res.stderr or res.stdout}")
        return False


CONVENTIONAL_COMMIT_PATTERN = re.compile(
    r"^(feat|fix|style|refactor|docs|test|chore|perf|build|ci)(\([a-z0-9._-]+\))?:\s+(.+)$"
)
JUNK_COMMIT_WORDS = {
    "wip", "test", "testing", "fix", "fixed", "asdf", "habijabi",
    "temp", "misc", "changes", "change", "update", "updated", "done", "ok", "commit",
}


def validate_commit_message(commit_message: str) -> str:
    """Enforce qualityful Conventional Commits and block configured forbidden or junk messages."""
    msg = (commit_message or "").strip()
    if not msg:
        raise ValueError("Commit message cannot be empty.")

    forbidden_terms = get_project_config().get("forbidden_commit_terms") or []
    for term in forbidden_terms:
        if term and re.search(term, msg, re.IGNORECASE):
            raise ValueError(f"Commit message must NOT mention forbidden term matching '{term}'.")

    match = CONVENTIONAL_COMMIT_PATTERN.match(msg)
    if not match:
        raise ValueError(
            "Commit message must follow Conventional Commits (e.g. 'feat(scope): clear summary of changes')."
        )

    subject = match.group(3).strip()
    words = [w.strip(".,!?:;()[]{}\"'`").lower() for w in subject.split() if w.strip(".,!?:;()[]{}\"'`")]
    if len(subject) < 10 or len(words) < 3 or all(w in JUNK_COMMIT_WORDS for w in words):
        raise ValueError(
            "Commit message is too vague or low-quality; provide at least 3 meaningful words describing the change."
        )
    return msg


def generate_commit_message(cwd=None, default_scope: str = "") -> str:
    """Generate a clean Conventional Commit message from currently staged files."""
    target_dir = cwd or BASE_DIR
    diff_res = run_cmd("git diff --cached --name-only", cwd=target_dir)
    files = [line.strip() for line in diff_res.stdout.splitlines() if line.strip()]

    if not files:
        scope = default_scope or "repo"
        return f"chore({scope}): sync repository state"

    if default_scope == "backend":
        return "feat(backend): update backend modules, routes, and tests"
    if default_scope == "frontend":
        return "feat(frontend): update UI views, components, and client assets"

    has_views = any(f.startswith("resources/views/") or f.startswith("public/assets/") for f in files)
    has_backend = any(f.startswith(("app/", "database/", "routes/")) for f in files)
    has_tests = any(f.startswith("tests/") for f in files)
    has_docs = any(f.startswith("openspec/") or f.endswith(".md") for f in files)
    has_tooling = any(f in ("scripts/agx.py", "scripts/orchestrator.py", "bin/agx.js", ".cursorrules") for f in files)

    if has_views and has_backend:
        return "feat(portal): update frontend views and backend modules"
    if has_views:
        return "feat(frontend): update UI views and client assets"
    if has_backend:
        return "feat(backend): update application controllers, routes, and models"
    if has_tooling:
        return "chore(agentix): update orchestration CLI and project rules"
    if has_tests:
        return "test(suite): update automated test coverage"
    if has_docs:
        return "docs(openspec): update project specifications and documentation"
    return "chore(repo): update project files"


def _commit_and_push_branch(worktree_dir: Path, branch_name: str, scope: str, explicit_msg: str, has_origin: bool) -> bool:
    """Stage, validate/commit, and push a worker branch in its worktree if dirty or ahead."""
    if not worktree_dir.exists():
        return True

    cur_branch = run_cmd("git branch --show-current", cwd=worktree_dir).stdout.strip()
    if cur_branch != branch_name:
        co_res = run_cmd(f"git checkout {branch_name}", cwd=worktree_dir)
        if co_res.returncode != 0:
            print(f"  [FAIL] Could not switch '{worktree_dir}' to '{branch_name}':\n{co_res.stderr or co_res.stdout}")
            return False

    run_cmd("git add -A", cwd=worktree_dir)
    has_staged = run_cmd("git diff --cached --quiet", cwd=worktree_dir).returncode != 0
    committed = False
    if has_staged:
        raw_msg = explicit_msg if explicit_msg else generate_commit_message(cwd=worktree_dir, default_scope=scope)
        try:
            final_msg = validate_commit_message(raw_msg)
        except ValueError as exc:
            print(f"  [ERROR] ({branch_name}) {exc}")
            return False

        safe_msg = final_msg.replace('"', '\\"')
        c_res = run_cmd(f'git commit -m "{safe_msg}"', cwd=worktree_dir)
        if c_res.returncode != 0:
            print(f"  [FAIL] Commit failed on '{branch_name}':\n{c_res.stderr or c_res.stdout}")
            return False
        print(f"  [OK] Local commit created on '{branch_name}': {final_msg}")
        committed = True

    if not has_origin:
        if committed:
            print(f"  [INFO] No 'origin' remote; local commit ready on '{branch_name}'.")
        return True

    # Push if we just committed, or if local branch has unpushed commits ahead of origin or main
    remote_ref = f"refs/remotes/origin/{branch_name}"
    has_remote_branch = run_cmd(f"git show-ref --verify --quiet {remote_ref}", cwd=worktree_dir).returncode == 0
    if has_remote_branch:
        ahead_count = int(run_cmd(f"git rev-list --count origin/{branch_name}..{branch_name}", cwd=worktree_dir).stdout.strip() or "0")
    else:
        ahead_count = int(run_cmd(f"git rev-list --count main..{branch_name}", cwd=worktree_dir).stdout.strip() or "0")

    if committed or ahead_count > 0:
        print(f"  -> Pushing '{branch_name}' to origin/{branch_name}...")
        p_res = run_cmd(f"git push -u origin {branch_name}", cwd=worktree_dir)
        if p_res.returncode != 0:
            print(f"  [FAIL] Push failed on '{branch_name}':\n{p_res.stderr or p_res.stdout}")
            return False
        print(f"  [OK] Pushed '{branch_name}' to origin/{branch_name}.")
    return True


def push_to_github(commit_message: str = ""):
    """Commit & push worker branches (agent/backend, agent/frontend) and root 'dev' changes."""
    print("[AGENTIX] Preparing GitHub push (agx push)...")

    explicit_msg = commit_message.strip() if commit_message and commit_message.strip() else ""
    if explicit_msg:
        try:
            explicit_msg = validate_commit_message(explicit_msg)
        except ValueError as exc:
            print(f"  [ERROR] {exc}")
            return False

    has_origin = run_cmd("git remote get-url origin", cwd=BASE_DIR).returncode == 0

    # 1. Commit & push backend and frontend worker branches in their own worktrees
    for agent_key, scope in [("backend-engineer", "backend"), ("frontend-engineer", "frontend")]:
        cfg = AGENTS.get(agent_key)
        if cfg:
            ok = _commit_and_push_branch(cfg["worktree"], cfg["branch"], scope, explicit_msg, has_origin)
            if not ok:
                return False

    # 2. Handle root workspace changes on 'dev' branch (if dirty or dev already exists)
    root_dirty = bool(run_cmd("git status --porcelain", cwd=BASE_DIR).stdout.strip())
    has_dev = run_cmd("git show-ref --verify --quiet refs/heads/dev", cwd=BASE_DIR).returncode == 0
    if root_dirty or has_dev:
        cur_branch = run_cmd("git branch --show-current", cwd=BASE_DIR).stdout.strip()
        if cur_branch != "dev":
            if has_dev:
                print(f"  -> Switching from '{cur_branch}' to existing 'dev' branch...")
                co_res = run_cmd("git checkout dev", cwd=BASE_DIR)
            else:
                print(f"  -> Branch 'dev' not found; creating 'dev' from '{cur_branch or 'HEAD'}'...")
                co_res = run_cmd("git checkout -b dev", cwd=BASE_DIR)
            if co_res.returncode != 0:
                print(f"  [FAIL] Could not switch to 'dev' branch:\n{co_res.stderr or co_res.stdout}")
                return False

        run_cmd("git add -A", cwd=BASE_DIR)
        has_staged = run_cmd("git diff --cached --quiet", cwd=BASE_DIR).returncode != 0
        if has_staged:
            raw_msg = explicit_msg if explicit_msg else generate_commit_message(cwd=BASE_DIR)
            try:
                final_msg = validate_commit_message(raw_msg)
            except ValueError as exc:
                print(f"  [ERROR] {exc}")
                return False

            safe_msg = final_msg.replace('"', '\\"')
            c_res = run_cmd(f'git commit -m "{safe_msg}"', cwd=BASE_DIR)
            if c_res.returncode != 0:
                print(f"  [FAIL] Commit failed:\n{c_res.stderr or c_res.stdout}")
                return False
            print(f"  [OK] Local commit created on 'dev': {final_msg}")

        if has_origin:
            print("  -> Pushing to origin dev...")
            p_res = run_cmd("git push -u origin dev", cwd=BASE_DIR)
            if p_res.returncode != 0:
                print(f"  [FAIL] Push failed:\n{p_res.stderr or p_res.stdout}")
                return False

    print("  [SUCCESS] Push complete. Run 'agx merge all' (or 'agx merge <branch>...') when ready to merge into 'main'.")
    return True


EXPORT_EXCLUDE_NAMES = {
    ".git", ".github", ".agents", ".agentix", ".claude", ".cursor", ".windsurf",
    ".cursorrules", ".windsurfrules", ".orchestrator.json",
    "agx", "agx.cmd", "agentix", "agentix.cmd",
    "AGENTS.md", "DOCUMENTATION.md", "USER_MANUAL.md", "CLAUDE.md", "CONVENTIONS.md",
    "UI-Mandatory.md", "ui-refactor.md", "gitcommit.md",
    "install.ps1", "install.sh", ".deployignore", ".gitattributes", ".npmignore",
    "tests", "node_modules", "dist", "__pycache__", ".DS_Store", "Thumbs.db"
}

EXPORT_EXCLUDE_REL_PATHS = {
    "scripts/agx.py",
    "scripts/orchestrator.py",
    "bin/agx.js",
}


def export_project(output_path: str = "", format_type: str = "zip"):
    """
    Export a clean production-ready package with ZERO orchestration files.
    Strips all AI agent files, worktrees, internal tests, scripts, and dev markdown.
    """
    import zipfile
    from datetime import datetime
    import shutil

    print("=" * 70)
    print(f"  Agentix: Exporting Clean Production Artifact for {PROJECT_NAME}")
    print("=" * 70)

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    clean_name = PROJECT_NAME.lower().replace(" ", "-")

    dist_dir = BASE_DIR / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)

    if not output_path:
        if format_type == "zip":
            target_path = dist_dir / f"{clean_name}-production-{timestamp}.zip"
        else:
            target_path = dist_dir / f"{clean_name}-production-{timestamp}"
    else:
        target_path = Path(output_path).resolve()
        target_path.parent.mkdir(parents=True, exist_ok=True)

    # Collect files
    files_to_pack = []
    for root, dirs, files in os.walk(BASE_DIR):
        root_path = Path(root)
        try:
            rel_root = root_path.relative_to(BASE_DIR)
        except ValueError:
            continue

        # Prune excluded directories
        dirs[:] = [
            d for d in dirs
            if d not in EXPORT_EXCLUDE_NAMES
            and not d.endswith("-lead")
            and not d.endswith("-backend")
            and not d.endswith("-frontend")
        ]

        # Skip if root itself is inside excluded name
        parts = rel_root.parts
        if any(p in EXPORT_EXCLUDE_NAMES for p in parts):
            continue

        for f in files:
            if f in EXPORT_EXCLUDE_NAMES or f.endswith(".pyc"):
                continue
            file_path = root_path / f
            rel_file = file_path.relative_to(BASE_DIR).as_posix()
            if rel_file in EXPORT_EXCLUDE_REL_PATHS:
                continue
            files_to_pack.append((file_path, rel_file))

    print(f"  -> Collected {len(files_to_pack)} clean production files.")
    print(f"  -> Stripped all AI agent files, worktrees, tests, and CLI runners.")

    if format_type == "zip":
        with zipfile.ZipFile(target_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for src_path, rel_dest in files_to_pack:
                zf.write(src_path, rel_dest)
        total_size_kb = target_path.stat().st_size / 1024
        print(f"  [OK] Production archive created: {target_path}")
        print(f"       Archive size: {total_size_kb:.2f} KB ({len(files_to_pack)} files)")
    else:
        if target_path.exists():
            shutil.rmtree(target_path)
        target_path.mkdir(parents=True, exist_ok=True)
        for src_path, rel_dest in files_to_pack:
            dest_file = target_path / rel_dest
            dest_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_path, dest_file)
        print(f"  [OK] Clean production directory created: {target_path}")
        print(f"       Total files: {len(files_to_pack)}")

    print("=" * 70)
    print("  [SUCCESS] 0 Agent/Orchestration files present in package. Ready to deploy!")
    print("=" * 70)
    return str(target_path), len(files_to_pack)


def detect_ui_track(change_name: str = "", prompt: str = "") -> str:
    """Detect whether a task targets the Admin Panel ('admin') or Public Portal ('public')."""
    text = f"{change_name} {prompt}".lower()
    admin_markers = (
        "admin", "rbac", "role", "permission", "audit", "2fa", "user-management",
        "site-settings", "static-pages", "priority", "cms", "dashboard", "analytics",
        "menu-builder", "geo", "breaking-news", "advertisement", "ad-engine",
        "sitemap", "push-notification", "newsletter", "jobs-cms",
        "utilities", "microsite", "crud", "formrequest", "datatable",
    )
    if any(marker in text for marker in admin_markers):
        return "admin"
    return "public"


def _find_requirements_file(explicit_path: Path = None) -> Path:
    """Locate the project requirements markdown file dynamically."""
    if explicit_path and explicit_path.exists():
        return explicit_path
    cfg_req = (get_project_config().get("requirements_file") or "").strip()
    if cfg_req:
        candidate = Path(cfg_req) if Path(cfg_req).is_absolute() else (BASE_DIR / cfg_req)
        if candidate.exists():
            return candidate
    for pattern in ("*_REQUIREMENTS.md", "REQUIREMENTS.md", "*_PRD.md", "PRD.md"):
        matches = sorted(BASE_DIR.glob(pattern))
        if matches:
            return matches[0]
    return BASE_DIR / "REQUIREMENTS.md"


def generate_codebase_map(output_path: Path = None) -> Path:
    """Deterministically generate a compact (<150 line) codebase index at .agentix/CODEBASE_MAP.md."""
    target = output_path or CODEBASE_MAP_FILE
    target.parent.mkdir(parents=True, exist_ok=True)

    def _list_php(rel_dir: str, strip_suffix: str = "") -> list:
        base = BASE_DIR / rel_dir
        if not base.exists():
            return []
        items = []
        for p in sorted(base.rglob("*.php")):
            rel = p.relative_to(base).as_posix().replace(".php", "")
            if strip_suffix and rel.endswith(strip_suffix):
                rel = rel[:-len(strip_suffix)]
            items.append(rel)
        return items

    def _extract_tables() -> list:
        mig_dir = BASE_DIR / "database" / "migrations"
        if not mig_dir.exists():
            return []
        tables = []
        pattern = re.compile(r"Schema::create\(\s*['\"]([a-zA-Z0-9_]+)['\"]")
        for p in sorted(mig_dir.glob("*.php")):
            try:
                content = p.read_text(encoding="utf-8", errors="ignore")
                for m in pattern.findall(content):
                    if m not in tables:
                        tables.append(m)
            except OSError:
                continue
        return tables

    def _extract_admin_route_prefixes() -> list:
        rfile = BASE_DIR / "routes" / "admin.php"
        if not rfile.exists():
            return []
        content = rfile.read_text(encoding="utf-8", errors="ignore")
        names = re.findall(r"->name\(\s*['\"]([^'\"]+)['\"]", content)
        prefixes = []
        for n in names:
            parts = n.split(".")
            key = ".".join(parts[:2]) if len(parts) >= 2 else n
            if key not in prefixes:
                prefixes.append(key)
        return prefixes

    models = _list_php("app/Models")
    services = _list_php("app/Services")
    policies = _list_php("app/Policies")
    events = _list_php("app/Events")
    listeners = _list_php("app/Listeners")
    controllers = _list_php("app/Http/Controllers")
    requests = _list_php("app/Http/Requests")
    tables = _extract_tables()
    admin_routes = _extract_admin_route_prefixes()

    slug = BASE_DIR.name.lower().replace("-", "_")
    nav_cfg = f"config/{slug}.php" if (BASE_DIR / "config" / f"{slug}.php").exists() else "config/"

    admin_comp_dir = BASE_DIR / "resources" / "views" / "components" / "admin"
    admin_components = (
        sorted(p.name.replace(".blade.php", "") for p in admin_comp_dir.glob("*.blade.php"))
        if admin_comp_dir.exists() else []
    )
    admin_view_dir = BASE_DIR / "resources" / "views" / "admin"
    admin_view_dirs = (
        sorted(p.name for p in admin_view_dir.iterdir() if p.is_dir())
        if admin_view_dir.exists() else []
    )

    lines = [
        f"# {PROJECT_NAME} Codebase Map (Auto-Generated — Do Not Edit Manually)",
        "",
        "Read this index BEFORE searching directories. Only open files listed in your slice contract.",
        "",
        "## 1. Database Tables (from `database/migrations/`)",
        f"- {', '.join(f'`{t}`' for t in tables) or 'None'}",
        "",
        "## 2. Backend Architecture",
        f"- **Models (`app/Models/`)**: {', '.join(models) or 'None'}",
        f"- **Policies (`app/Policies/`)**: {', '.join(policies) or 'None'}",
        f"- **Services (`app/Services/`)**: {', '.join(services) or 'None'}",
        f"- **Events (`app/Events/`)**: {', '.join(events) or 'None'}",
        f"- **Listeners (`app/Listeners/`)**: {', '.join(listeners) or 'None'}",
        f"- **Controllers (`app/Http/Controllers/`)**: {', '.join(controllers) or 'None'}",
        f"- **FormRequests (`app/Http/Requests/`)**: {', '.join(requests) or 'None'}",
        "",
        "## 3. Routing & Navigation",
        f"- **Admin Route Groups (`routes/admin.php`)**: {', '.join(f'`{r}.*`' for r in admin_routes) or 'None'}",
        f"- **Navigation Config**: `{nav_cfg}`",
        "",
        "## 4. Admin Blade Contract (`resources/views/layouts/admin.blade.php`)",
        "- Extend `@extends('layouts.admin')`; use `@section('title', '...')`, `@section('admin-content')`, `@push('styles')`, `@section('scripts')`.",
        "- Wrap content in `<div class=\"main-content\"><div class=\"page-content mb-4\"><div class=\"container-fluid\">`.",
        f"- **Reusable Components (`<x-admin.*>`)**: {', '.join(f'`<x-admin.{c}>`' for c in admin_components) or 'None'}",
        f"- **Existing Admin View Modules (`resources/views/admin/`)**: {', '.join(admin_view_dirs) or 'None'}",
        "",
        "## 5. Modular Specs (`.agentix/specs/`)",
        "- Read ONLY the spec file matching your target Priority (e.g., `.agentix/specs/p03-categories-menus.md`), NOT the full requirements doc.",
        "",
    ]

    target.write_text("\n".join(lines), encoding="utf-8")
    print(f"[AGENTIX] Codebase map updated: {target} ({len(lines)} lines)")
    return target


PRIORITY_SPEC_SLUGS = {
    0: "p00-foundation",
    1: "p01-users-rbac-audit",
    2: "p02-site-identity-pages",
    3: "p03-categories-menus",
    4: "p04-geo-management",
    5: "p05-articles-cms",
    6: "p06-breaking-news",
    7: "p07-multimedia-opinion",
    8: "p08-ads-monetization",
    9: "p09-seo-sitemaps",
    10: "p10-push-newsletter",
    11: "p11-jobs-utilities",
    12: "p12-events-tournaments",
    13: "p13-analytics-dashboard",
}


def split_requirements_specs(source_path: Path = None, output_dir: Path = None) -> list:
    """Split a project requirements markdown file into per-priority spec files under .agentix/specs/."""
    src = _find_requirements_file(source_path)
    out_dir = output_dir or SPECS_DIR
    if not src.exists():
        print(f"[AGENTIX] Warning: Requirements file not found at {src}")
        return []

    out_dir.mkdir(parents=True, exist_ok=True)
    text = src.read_text(encoding="utf-8")
    lines = text.splitlines()

    created_files = []
    markers = []
    p_re = re.compile(r"^###\s+Priority\s+(\d+):\s*(.+)$")
    s_re = re.compile(r"^##\s+4\.\s+Database Relational Entity Architecture")

    for idx, line in enumerate(lines):
        m_p = p_re.match(line)
        if m_p:
            markers.append((idx, "priority", int(m_p.group(1)), m_p.group(2).strip()))
            continue
        if s_re.match(line):
            markers.append((idx, "erd", None, "ERD & Scaling Strategy"))

    index_lines = [
        "# Modular Priority Specs Index",
        "",
        f"Load ONLY the relevant priority file instead of the full `{src.name}`.",
        "",
    ]

    for i, (start_idx, kind, p_num, title) in enumerate(markers):
        end_idx = markers[i + 1][0] if i + 1 < len(markers) else len(lines)
        chunk = "\n".join(lines[start_idx:end_idx]).strip() + "\n"
        if kind == "priority":
            slug = PRIORITY_SPEC_SLUGS.get(p_num, f"p{p_num:02d}-module")
            dest = out_dir / f"{slug}.md"
            index_lines.append(f"- **Priority {p_num}**: `{dest.name}` — {title}")
        else:
            dest = out_dir / "erd-and-scaling.md"
            index_lines.append(f"- **Architecture**: `{dest.name}` — {title}")

        dest.write_text(chunk, encoding="utf-8")
        created_files.append(dest)

    readme = out_dir / "README.md"
    readme.write_text("\n".join(index_lines) + "\n", encoding="utf-8")
    created_files.append(readme)
    print(f"[AGENTIX] Split {len(created_files)} modular spec files into {out_dir}")
    return created_files


def resolve_spec_file(change_name: str = "", prompt: str = "", explicit_spec: str = "") -> str:
    """Resolve the single smallest relevant spec file path for a feature or priority."""
    if explicit_spec:
        candidate = Path(explicit_spec)
        if not candidate.is_absolute():
            candidate = BASE_DIR / explicit_spec
        if candidate.exists():
            return str(candidate.relative_to(BASE_DIR).as_posix())

    req_file = _find_requirements_file()
    fallback_req = req_file.name if req_file.exists() else "REQUIREMENTS.md"

    if not SPECS_DIR.exists():
        return fallback_req

    text = f"{change_name} {prompt}".lower()
    m = re.search(r"(?:priority|prio|\bp)\s*[-_:]?\s*(\d{1,2})\b", text)
    if m:
        p_num = int(m.group(1))
        slug = PRIORITY_SPEC_SLUGS.get(p_num)
        if slug and (SPECS_DIR / f"{slug}.md").exists():
            return f".agentix/specs/{slug}.md"

    keyword_map = [
        (("foundation", "media-studio", "ckeditor"), "p00-foundation"),
        (("rbac", "2fa", "audit", "user-management", "role", "permission"), "p01-users-rbac-audit"),
        (("site-identity", "site-settings", "static-page", "branding", "watermark"), "p02-site-identity-pages"),
        (("category", "categories", "menu", "taxonomy", "ticker"), "p03-categories-menus"),
        (("geo", "division", "district", "upazila", "country-map"), "p04-geo-management"),
        (("article", "news", "cms", "live-blog", "revision"), "p05-articles-cms"),
        (("breaking", "flash-alert"), "p06-breaking-news"),
        (("video", "photo", "multimedia", "opinion", "columnist"), "p07-multimedia-opinion"),
        (("ad", "ads", "advertisement", "monetization"), "p08-ads-monetization"),
        (("seo", "sitemap", "rss", "redirect", "indexing"), "p09-seo-sitemaps"),
        (("push", "notification", "newsletter", "subscriber"), "p10-push-newsletter"),
        (("job", "career", "prayer", "namaz", "weather", "zakat", "market"), "p11-jobs-utilities"),
        (("event", "tournament", "election", "poll", "microsite"), "p12-events-tournaments"),
        (("dashboard", "analytics", "visitor", "ctr"), "p13-analytics-dashboard"),
    ]
    for keywords, slug in keyword_map:
        if any(kw in text for kw in keywords) and (SPECS_DIR / f"{slug}.md").exists():
            return f".agentix/specs/{slug}.md"

    return ".agentix/specs/README.md" if (SPECS_DIR / "README.md").exists() else fallback_req


def enrich_backend_prompt(raw_prompt: str, change_name: str = "") -> str:
    """Enrich the backend prompt with mandatory architecture, DB optimization, and adversarial test rules."""
    return f"""### BACKEND TASK DIRECTIVE ({PROJECT_NAME} Architecture)
Feature / Module Context: {change_name or 'Feature Implementation'}

{raw_prompt}

MANDATORY ARCHITECTURAL & DATABASE OPTIMIZATION STANDARDS:
1. Framework & Skills: Adhere strictly to `laravel-expert`, `laravel-best-practices`, and `laravel-security-audit`.
2. Architecture: Implement clean FormRequests, dedicated Controller methods, and strongly-typed Eloquent Models/casts.
3. Database Optimization (MANDATORY):
   - Zero N+1 Queries: Always eager-load relationships via `with()` or `loadMissing()`. Never lazy-load inside loops.
   - Deadlock Prevention: Keep transactions short and atomic using `DB::transaction()`. Order record lock acquisitions consistently.
   - Proper Indexing: Add indexes in migrations for foreign keys, tenant column (e.g. `school_id`), search criteria, and sorting fields.
   - Data Consistency: Use explicit database constraints (cascade/restrict) and atomic operations.
4. Adversarial & Edge Case Automated Testing ("Break it to make it unbreakable"):
   - Write Unit tests in `tests/Unit/` and Feature tests in `tests/Feature/`.
   - Actively try to break the code by testing: null inputs, invalid data types, tenant boundary violations, empty records, and duplicate submissions.
   - If tests fail or bugs are exposed, fix the implementation immediately and re-run tests until 100% green.
5. Worktree Commit & PR:
   - When verified, stage changes and create 1 qualityful Conventional Commit: `git commit -m "feat(backend): <detailed summary>"`
   - NEVER create junk/WIP commits and NEVER push to GitHub.
   - Output summary of files created/changed, tests executed, and commit SHA.
"""


def enrich_admin_frontend_prompt(raw_prompt: str, change_name: str = "") -> str:
    """Lean Admin Panel Blade directive avoiding public-portal ui-refactor bloat."""
    return f"""### ADMIN FRONTEND DIRECTIVE ({PROJECT_NAME} Admin Blade)
Feature / Module Context: {change_name or 'Admin UI Implementation'}

{raw_prompt}

ADMIN BLADE CONTRACT (CONCISE):
1. Layout: `@extends('layouts.admin')` with `@section('title')`, `@section('admin-content')`, `@push('styles')`, `@section('scripts')`.
2. Structure: Wrap inside `<div class="main-content"><div class="page-content mb-4"><div class="container-fluid">` and `<x-admin.page-header>`.
3. Reuse Components: Use existing `<x-admin.*>` components (`page-header`, `alert-banner`, `ckeditor`, `choices-select`, `datetime-picker`) and Bootstrap 5 / existing project utility classes.
4. Reference Only: Read at most 1 existing admin module view — DO NOT scan public portal views or `ui-refactor.md`.
5. Compliance: Zero dead buttons/links, dark+light mode safe, mobile responsive, accessible labels.
6. Git Rule: Do NOT run `git add`, `git commit`, or `git push`. Output only changed file paths and check status.
"""


def enrich_frontend_prompt(raw_prompt: str, change_name: str = "", track: str = "public") -> str:
    """Enrich the frontend prompt based on track ('public', 'admin', or 'auto')."""
    resolved_track = detect_ui_track(change_name, raw_prompt) if track == "auto" else track
    if resolved_track == "admin":
        return enrich_admin_frontend_prompt(raw_prompt, change_name)

    return f"""### FRONTEND TASK DIRECTIVE ({PROJECT_NAME} UI/UX)
Feature / Module Context: {change_name or 'UI Implementation'}

{raw_prompt}

MANDATORY UI/UX & REFACTORING STANDARDS:
1. Design System & Consistency (CRITICAL):
   - Ingest approved design tokens from `DESIGN_TOKENS.md` and `design-tokens.css`.
   - Inspect existing production views or reference templates in `resources/views/`.
   - Adhere to the established layout container, card styling, typography, and color palette.
2. Mandatory UI Refinement via `ui-refactor.md` & `unslop`:
   Apply the 7 Master UI Recipes from `ui-refactor.md` to refine the interface:
   - Recipe 1 (Sharpen Message): Clear promise headline with ONE focal accent span.
   - Recipe 2 (Break Symmetry): Asymmetric 60/40 or 65/35 grid (`lg:grid-cols-12`) with floating anchor badges.
   - Recipe 3 (Build Argument): Uniform `.section-header-block` (kicker + title + subtitle) and hairline dividers.
   - Recipe 4 (Pick the Winner): Elevate flagship tier (60% weight) over identical cards; quiet secondary items.
   - Recipe 5 (Scale the Type): 4-tier scale (Headline text-3xl to 5xl, Card text-lg to 2xl, Body text-sm to base with leading-relaxed, Kicker text-xs).
   - Recipe 6 (Give Color Meaning): Brand accent for identity, warm amber strictly for Primary CTAs/conversions, notice sky-blue for alerts, calm neutral base (`border-slate-200/90`).
   - Recipe 7 (Add a Signature): Section kicker with pulsing dot (`.section-kicker-dot`), hairline dividers, and micro-interactions.
   - If the screen still reads AI-generated, run the `.agents/skills/unslop` audit and nine passes following `.agents/skills/unslop/AGENTIX.md`.
3. UI-Mandatory Compliance:
   - No placeholder buttons or dead links. All buttons/links must have valid actionable targets or routes.
   - Full responsive support (mobile natural stack, desktop editorial grid).
4. Worktree Commit & PR:
   - Stage changes and create 1 qualityful Conventional Commit: `git commit -m "feat(frontend): <detailed summary>"`
   - NEVER create junk/WIP commits and NEVER push to GitHub.
   - Output summary of views/components modified, responsiveness checks, and commit SHA.
"""


def _rel_display(path: Path) -> str:
    """Return a clean repo-relative POSIX path when inside BASE_DIR, else string path."""
    try:
        return path.relative_to(BASE_DIR).as_posix()
    except ValueError:
        return str(path)


def enrich_micro_slice_prompt(
    slice_cfg: dict,
    plan_file: Path,
    contract: dict,
    change_name: str,
    track: str = "admin",
) -> str:
    """Build a token-efficient bounded prompt for a single micro-session slice."""
    allowlist = slice_cfg.get("files_allowlist") or []
    allow_text = ", ".join(allowlist) if allowlist else "Only files directly needed for this slice"
    contract_json = json.dumps(contract, ensure_ascii=False, indent=2)
    agent = slice_cfg.get("agent", "backend-engineer")
    role_rules = (
        "Thin Controllers, FormRequests, Policies, Services, zero N+1 (`with()`), proper indexes, `DB::transaction()`, and targeted PHPUnit tests."
        if agent == "backend-engineer"
        else (
            "Extend `layouts.admin` (`@section('admin-content')`, `<x-admin.page-header>`), Bootstrap 5 / project utilities, zero dead links, responsive."
            if track == "admin"
            else "Follow existing portal views, responsive layout, zero dead buttons/links, no AI slop (`.agents/skills/unslop/` if needed)."
        )
    )

    return f"""[MICRO-SESSION SLICE: {slice_cfg.get('id', 'slice')} | CHANGE: {change_name}]
Task: {slice_cfg.get('prompt', '')}

CONTEXT BOUNDARIES (STRICT TOKEN-SAVING RULES):
1. Read `.agentix/CODEBASE_MAP.md` and `{_rel_display(plan_file)}` ONLY if needed; do NOT scan unrelated directories or read full requirements docs.
2. Allowed Files Scope: {allow_text}
3. Shared Contract:
```json
{contract_json}
```
4. Engineering Rules: {role_rules}
5. Git Gate: NEVER run `git add`, `git commit`, or `git push`.
6. Compressed Output: Reply in <= 10 lines listing only changed `path:line`, commands/tests run, and PASS/BLOCKED status.
"""


def build_planner_prompt(change_name: str, raw_prompt: str, spec_rel_path: str, track: str) -> str:
    """Build a compact prompt for Micro-Session 0 (Architect/Planner)."""
    return f"""Create a micro-session execution plan for `{change_name}` (track: `{track}`).

User Request:
{raw_prompt}

Read ONLY:
1. `.agentix/CODEBASE_MAP.md`
2. `{spec_rel_path}`

Output ONLY valid JSON (no markdown commentary outside JSON) matching this structure:
{{
  "track": "{track}",
  "test_filter": "PascalCaseTestName",
  "contract": {{
    "tables": ["..."],
    "models": ["..."],
    "routes": [{{"method": "GET", "uri": "/admin/...", "name": "admin...."}}],
    "permissions": ["..."],
    "view_vars": {{}}
  }},
  "slices": [
    {{
      "id": "slice-1-schema",
      "agent": "backend-engineer",
      "tier": "fast",
      "depends_on": [],
      "files_allowlist": ["database/migrations/...", "app/Models/..."],
      "prompt": "Exact concise instructions for this slice."
    }}
  ]
}}

Rules for slices:
- Split into 3 to 5 focused slices max (sweet spot: avoid >5 slices).
- Use `tier`: `"fast"` for migrations, models, FormRequests, standard CRUD Blade views; `"balanced"` for services, policies, controllers, tests.
- Put independent slices with empty/satisfied `depends_on` so they run in parallel.
- Do NOT edit application code in this planning step.
"""


def build_default_micro_slices(change_name: str, raw_prompt: str, track: str) -> dict:
    """Deterministic fallback plan if planner output cannot be parsed."""
    test_filter = "".join(word.capitalize() for word in re.split(r"[-_\s]+", change_name) if word) + "Test"
    return {
        "track": track,
        "test_filter": test_filter,
        "contract": {
            "change": change_name,
            "summary": raw_prompt[:300],
        },
        "slices": [
            {
                "id": "slice-1-backend-data",
                "agent": "backend-engineer",
                "tier": "fast",
                "depends_on": [],
                "files_allowlist": ["database/migrations/", "app/Models/", "app/Policies/", "app/Http/Requests/"],
                "prompt": f"Implement database migrations, Eloquent models with casts/relations/indexes, Policies, and FormRequests for: {raw_prompt}",
            },
            {
                "id": "slice-2-backend-logic-tests",
                "agent": "backend-engineer",
                "tier": "balanced",
                "depends_on": ["slice-1-backend-data"],
                "files_allowlist": ["app/Services/", "app/Http/Controllers/", "routes/", "config/", "tests/Feature/", "tests/Unit/"],
                "prompt": f"Implement Service, thin Controller, routes/nav config, and Feature/Unit adversarial tests for: {raw_prompt}. Run targeted tests.",
            },
            {
                "id": "slice-3-frontend-views",
                "agent": "frontend-engineer",
                "tier": "fast",
                "depends_on": ["slice-1-backend-data"],
                "files_allowlist": ["resources/views/"],
                "prompt": f"Implement Blade/UI views matching backend routes/view contracts for: {raw_prompt}",
            },
        ],
    }


def parse_planner_output(raw_text: str, change_name: str, raw_prompt: str, track: str) -> dict:
    """Extract JSON plan from agy planner stdout (supports plain JSON, code fences, or agy JSON envelope)."""
    text = (raw_text or "").strip()
    candidates = [text]

    # Unwrap agy --output-format json envelope if present
    try:
        outer = json.loads(text)
        if isinstance(outer, dict):
            if "slices" in outer and isinstance(outer["slices"], list):
                return outer
            for key in ("result", "output", "response", "text", "content"):
                val = outer.get(key)
                if isinstance(val, str):
                    candidates.insert(0, val)
                elif isinstance(val, dict) and "slices" in val:
                    return val
    except Exception:
        pass

    for candidate in candidates:
        fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", candidate, re.DOTALL)
        if fenced:
            try:
                parsed = json.loads(fenced.group(1))
                if isinstance(parsed, dict) and isinstance(parsed.get("slices"), list) and parsed["slices"]:
                    return parsed
            except Exception:
                pass

        brace_start = candidate.find("{")
        brace_end = candidate.rfind("}")
        if brace_start != -1 and brace_end > brace_start:
            try:
                parsed = json.loads(candidate[brace_start:brace_end + 1])
                if isinstance(parsed, dict) and isinstance(parsed.get("slices"), list) and parsed["slices"]:
                    return parsed
            except Exception:
                pass

    return build_default_micro_slices(change_name, raw_prompt, track)


async def run_micro_pipeline(
    change_name: str,
    prompt: str,
    spec_file: str = "",
    test_filter: str = "",
    track: str = "auto",
    visual_qa_url: str = "",
    run_qa: bool = False,
    qa_url: str = "",
    skip_archive: bool = False,
    skip_push: bool = True,
):
    """Execute token-optimized autonomous micro-session pipeline (Planner -> Wave Slices -> Targeted Test/Fix -> Integrate)."""
    print("\n" + "=" * 70)
    print(f"  Agentix (agx): Autonomous Micro-Session Pipeline for '{change_name}'")
    print("=" * 70)

    resolved_track = detect_ui_track(change_name, prompt) if track == "auto" else track

    print("\n>>> Phase 1: Pre-flight Sync & Codebase Map Refresh...")
    sync_worktrees()
    if not SPECS_DIR.exists():
        split_requirements_specs()
    generate_codebase_map()
    spec_rel_path = resolve_spec_file(change_name, prompt, explicit_spec=spec_file)
    print(f"  [SPEC] Using focused spec: {spec_rel_path} (track={resolved_track})")

    print("\n>>> Phase 2: Micro-Session 0 — Architect Planner (heavy tier)...")
    planner_prompt = build_planner_prompt(change_name, prompt, spec_rel_path, resolved_track)
    planner_res = await run_agent_task(
        "team-lead",
        planner_prompt,
        BASE_DIR,
        tier="heavy",
        disable_slash_commands=True,
    )
    plan_data = parse_planner_output(planner_res.get("stdout", ""), change_name, prompt, resolved_track)

    plan_dir = PLANS_DIR / change_name
    plan_dir.mkdir(parents=True, exist_ok=True)
    plan_file = plan_dir / "slices.json"
    plan_file.write_text(json.dumps(plan_data, indent=2, ensure_ascii=False), encoding="utf-8")
    slices = plan_data.get("slices", [])
    contract = plan_data.get("contract", {})
    print(f"  [PLAN] Saved {len(slices)} micro-slices to {_rel_display(plan_file)}")

    print("\n>>> Phase 3: Executing Micro-Session Waves...")
    completed = set()
    remaining = list(slices)
    wave_num = 1
    while remaining:
        ready = [s for s in remaining if all(dep in completed for dep in (s.get("depends_on") or []))]
        if not ready:
            ready = [remaining[0]]

        print(f"  -> Wave {wave_num}: launching {len(ready)} micro-slice(s)...")
        wave_tasks = []
        for s in ready:
            agent_name = s.get("agent", "backend-engineer")
            if agent_name not in AGENTS:
                agent_name = "backend-engineer"
            tier = s.get("tier", "fast")
            slice_prompt = enrich_micro_slice_prompt(s, plan_file, contract, change_name, track=resolved_track)
            wave_tasks.append(
                run_agent_task(
                    agent_name,
                    slice_prompt,
                    AGENTS[agent_name]["worktree"],
                    tier=tier,
                    disable_slash_commands=True,
                )
            )

        wave_results = await asyncio.gather(*wave_tasks)
        for s, res in zip(ready, wave_results):
            print(f"     [{s.get('id')}] ({s.get('tier', 'fast')}) -> exit {res['returncode']}")
            completed.add(s.get("id"))
        remaining = [s for s in remaining if s.get("id") not in completed]
        wave_num += 1

    print("\n>>> Phase 4: Review & Targeted Test Gate...")
    review_diffs()
    filter_target = test_filter or plan_data.get("test_filter") or change_name.replace("-", "").replace("_", "")
    test_code = run_tests(filter_target)

    if test_code != 0:
        print("\n>>> Phase 4b: Targeted Auto-Fix Micro-Session (balanced tier)...")
        fix_prompt = (
            f"Targeted test run `php artisan test --filter={filter_target}` failed for `{change_name}`. "
            f"Run `php artisan test --filter={filter_target}`, fix ONLY the failing code/tests per `{_rel_display(plan_file)}`, "
            "and re-run until green. Do NOT run git add/commit/push."
        )
        await run_agent_task(
            "backend-engineer",
            fix_prompt,
            AGENTS["backend-engineer"]["worktree"],
            tier="balanced",
            disable_slash_commands=True,
        )
        test_code = run_tests(filter_target)

    print("\n>>> Phase 5: Integration & Codebase Map Refresh...")
    integrated = integrate_branches(filter_target)
    if not integrated:
        print("[ERROR] Integration failed. Inspect git status.")
        return False

    generate_codebase_map()

    if visual_qa_url:
        vqa_base = (BASE_DIR / "tests" / "visual-qa") if (BASE_DIR / "tests" / "visual-qa").exists() else (BASE_DIR / ".agentix" / "visual-qa")
        vqa_out = str(vqa_base / "screenshots" / change_name)
        run_visual_qa(url=visual_qa_url, output_dir=vqa_out)

    if run_qa or qa_url:
        print("\n>>> Phase 5b: Optional SQA Gate (sqa-engineer)...")
        if qa_url:
            run_sqa_smoke(url=qa_url, output_dir=str(QA_DIR / change_name))
        await run_sqa_gate(change_name=change_name, url=qa_url or visual_qa_url, test_filter=filter_target)

    if not skip_archive:
        archive_change(change_name)

    if not skip_push:
        commit_msg = f"feat({change_name}): implement module via micro-session pipeline"
        push_to_github(commit_msg)

    print("\n" + "=" * 70)
    print(f"  [SUCCESS] Micro-Session Pipeline Complete for '{change_name}'!")
    print("=" * 70 + "\n")
    return True


async def run_feature_pipeline(
    change_name: str,
    prompt: str,
    test_filter: str = "",
    skip_archive: bool = False,
    skip_push: bool = True,
    visual_qa_url: str = "",
    run_qa: bool = False,
    qa_url: str = "",
    micro: bool = False,
    track: str = "auto",
    spec_file: str = "",
):
    """Execute complete end-to-end autonomous feature development pipeline."""
    if micro:
        return await run_micro_pipeline(
            change_name=change_name,
            prompt=prompt,
            spec_file=spec_file,
            test_filter=test_filter,
            track=track,
            visual_qa_url=visual_qa_url,
            run_qa=run_qa,
            qa_url=qa_url,
            skip_archive=skip_archive,
            skip_push=skip_push,
        )

    print("\n" + "=" * 70)
    print(f"  Agentix (agx): Autonomous Feature Pipeline for '{change_name}'")
    print("=" * 70)

    # 1. Pre-flight sync
    print("\n>>> Phase 1: Pre-flight Worktree Sync (agx sync)...")
    sync_worktrees()

    # 2. OpenSpec check / proposal initialization
    print(f"\n>>> Phase 2: Verifying OpenSpec Change '{change_name}'...")
    check_change = run_cmd(f"{OPENSPEC_CMD} status --change {change_name} --json", cwd=BASE_DIR)
    if check_change.returncode != 0:
        print(f"  -> Change '{change_name}' not found. Initializing new OpenSpec change...")
        run_cmd(f"{OPENSPEC_CMD} new change {change_name}", cwd=BASE_DIR)
    else:
        print(f"  [OK] OpenSpec change '{change_name}' is active.")

    # 3. Formulate enriched directives
    print("\n>>> Phase 3: Constructing Enriched Subagent Task Directives...")
    backend_prompt = enrich_backend_prompt(prompt, change_name)
    resolved_track = detect_ui_track(change_name, prompt) if track == "auto" else track
    frontend_prompt = enrich_frontend_prompt(prompt, change_name, track=resolved_track)

    # 4. Parallel Dispatch
    print("\n>>> Phase 4: Launching Concurrent Workers in Isolated Worktrees (agx run)...")
    tasks = [
        run_agent_task("backend-engineer", backend_prompt, AGENTS["backend-engineer"]["worktree"]),
        run_agent_task("frontend-engineer", frontend_prompt, AGENTS["frontend-engineer"]["worktree"]),
    ]
    results = await asyncio.gather(*tasks)

    print("\n" + "=" * 70)
    print("  Workers Completed Execution")
    print("=" * 70)
    for r in results:
        print(f"[{r['agent'].upper()}] Exit Code: {r['returncode']}")

    # 5. Review PR diffs
    print("\n>>> Phase 5: Team Lead PR Review (agx review)...")
    review_diffs()

    # 6. Test Gate
    filter_target = test_filter or change_name.replace("-", "").replace("_", "")
    print(f"\n>>> Phase 6: Automated Test Suite Gate (Filter: '{filter_target}')...")
    test_code = run_tests(filter_target)

    if test_code != 0:
        print("\n[WARNING] Tests failed or target tests not yet present on main branch.")
        print("Lead will proceed with integration if branch diffs are verified.")

    # 7. Integration
    print("\n>>> Phase 7: Integrating Worker Branches into main (agx integrate)...")
    integrated = integrate_branches(filter_target)
    if not integrated:
        print("[ERROR] Integration failed. Please inspect git status.")
        return False

    # 8. Visual QA Gate (if URL provided)
    if visual_qa_url:
        print("\n>>> Phase 8: Executing Visual QA Browser Audit (agx vqa)...")
        vqa_base = (BASE_DIR / "tests" / "visual-qa") if (BASE_DIR / "tests" / "visual-qa").exists() else (BASE_DIR / ".agentix" / "visual-qa")
        vqa_out = str(vqa_base / "screenshots" / change_name)
        run_visual_qa(url=visual_qa_url, output_dir=vqa_out)
    else:
        print("\n>>> Phase 8: Skipping automated browser screenshot capture (no --visual-qa-url provided).")

    if run_qa or qa_url:
        print("\n>>> Phase 8b: Optional SQA Gate (sqa-engineer)...")
        if qa_url:
            run_sqa_smoke(url=qa_url, output_dir=str(QA_DIR / change_name))
        await run_sqa_gate(change_name=change_name, url=qa_url or visual_qa_url, test_filter=filter_target)

    # 9. Archive OpenSpec Change
    if not skip_archive:
        print("\n>>> Phase 9: Archiving OpenSpec Change...")
        archive_change(change_name)
    else:
        print("\n>>> Phase 9: Skipping OpenSpec archive as requested.")

    # 10. Commit & Push to GitHub
    if not skip_push:
        print("\n>>> Phase 10: Staging & Pushing to GitHub (agx push)...")
        commit_msg = f"feat({change_name}): implement end-to-end module with verified UI and tests"
        push_to_github(commit_msg)
    else:
        print("\n>>> Phase 10: Skipping GitHub push as requested.")

    print("\n" + "=" * 70)
    print(f"  [SUCCESS] Feature '{change_name}' Pipeline Complete!")
    print("=" * 70 + "\n")
    return True


def normalize_argv(argv):
    """Normalize shorthand subcommands so 'agx st' -> 'agx status', 'agx vqa' -> 'agx visual-qa', etc."""
    if len(argv) < 2:
        return argv

    aliases = {
        "st": "status",
        "run": "run-parallel",
        "parallel": "run-parallel",
        "diff": "review",
        "t": "test",
        "vqa": "visual-qa",
        "sqa": "qa",
        "merge": "integrate",
        "p": "push",
        "auto": "pipeline",
        "d": "dispatch",
        "self-test": "self-test",
        "selftest": "self-test",
        "export": "export",
        "bundle": "export",
        "pack": "export",
        "clean": "tidy",
        "organize": "tidy",
    }

    cmd = argv[1].lower()
    if cmd in aliases:
        argv[1] = aliases[cmd]

    return argv


async def main_async():
    sys.argv = normalize_argv(sys.argv)
    parser = argparse.ArgumentParser(
        prog="agx",
        description=f"Agentix (agx) — Universal Multi-Agent Orchestrator for {PROJECT_NAME}"
    )
    subparsers = parser.add_subparsers(dest="action", help="Action to execute")

    # Init
    init_p = subparsers.add_parser("init", help="Initialize organized Agentix workspace, git worktrees, and config")
    init_p.add_argument("--scaffold", action="store_true", help="Force copying .agents/ and organized docs into workspace")
    init_p.add_argument("--no-scaffold", action="store_true", help="Skip copying .agents/ and docs (worktrees/config only)")
    init_p.add_argument("--no-root-agents", action="store_true", help="Do not write AGENTS.md at project root")
    init_p.add_argument("--clean", action="store_true", help="Also tidy any legacy scattered root Agentix files")

    # Tidy / Organize (aliases: clean, organize)
    tidy_p = subparsers.add_parser("tidy", help="Organize scattered root Agentix files into .agentix/ and IDE folders (alias: organize)")
    tidy_p.add_argument("--dry-run", action="store_true", help="Preview file moves/removals without modifying disk")

    # Status (aliases: st)
    subparsers.add_parser("status", help="Show worktree and agent statuses (alias: st)")

    # Sync
    subparsers.add_parser("sync", help="Synchronize all worktrees with main")

    # Dispatch single agent (aliases: d)
    dispatch_p = subparsers.add_parser("dispatch", help="Dispatch task to a specific worker (alias: d)")
    dispatch_p.add_argument("-a", "--agent", required=True, choices=["backend-engineer", "frontend-engineer", "team-lead", "design-engineer", "visual-qa", "sqa-engineer"])
    dispatch_p.add_argument("-p", "--prompt", required=True, help="Task prompt for the agent")
    dispatch_p.add_argument("--tier", default="", choices=["", "heavy", "balanced", "fast", "lite"], help="Model/effort tier preset")
    dispatch_p.add_argument("--model", default="", help="Explicit agy model ID override")
    dispatch_p.add_argument("--effort", default="", help="Explicit reasoning effort override (low|medium|high)")
    dispatch_p.add_argument("--disable-slash-commands", action="store_true", help="Disable slash command expansion to save tokens")

    # Parallel dispatch (aliases: run, parallel)
    parallel_p = subparsers.add_parser("run-parallel", help="Dispatch concurrent tasks to backend & frontend workers (alias: run)")
    parallel_p.add_argument("-b", "--backend", required=True, help="Task prompt for backend-engineer")
    parallel_p.add_argument("-f", "--frontend", required=True, help="Task prompt for frontend-engineer")
    parallel_p.add_argument("--tier", default="", choices=["", "heavy", "balanced", "fast", "lite"], help="Optional model tier preset")

    # Codebase map & modular spec splitter
    subparsers.add_parser("map", help="Generate/refresh compact .agentix/CODEBASE_MAP.md index (0 LLM tokens)")
    specs_p = subparsers.add_parser("specs", help="Split project requirements markdown into .agentix/specs/ priority files")
    specs_p.add_argument("--source", default="", help="Optional path to requirements markdown file")

    # Review (aliases: diff)
    subparsers.add_parser("review", help="Inspect git diff across agent branches (alias: diff)")

    # Self-test
    subparsers.add_parser("self-test", help="Run comprehensive automated test suite for Agentix Orchestrator")

    # Export / Bundle (aliases: bundle, pack)
    export_p = subparsers.add_parser("export", help="Export clean production package stripping all agent & orchestration files (alias: bundle)")
    export_p.add_argument("-o", "--output", default="", help="Output zip or directory path")
    export_p.add_argument("--dir", action="store_true", help="Export as directory instead of zip archive")

    # Test (aliases: t)
    test_p = subparsers.add_parser("test", help="Run automated test suite (alias: t)")
    test_p.add_argument("-f", "--filter", default="", help="Filter test case or class name")
    test_p.add_argument("--self", action="store_true", help="Run Agentix self-test suite instead of target project tests")

    # Visual QA (aliases: vqa)
    vqa_p = subparsers.add_parser("visual-qa", help="Run Playwright multi-viewport visual QA screenshot capture (alias: vqa)")
    vqa_p.add_argument("-u", "--url", default="", help="Target webpage URL (e.g. http://127.0.0.1:8000/classes)")
    vqa_p.add_argument("--file", default="", help="Target local HTML file")
    vqa_p.add_argument("-o", "--output", default="", help="Output directory for screenshots")

    # Functional SQA (alias: sqa)
    qa_p = subparsers.add_parser("qa", help="Run functional SQA checks: Playwright E2E smoke, targeted tests, or sqa-engineer audit (alias: sqa)")
    qa_p.add_argument("-u", "--url", default="", help="Target URL for Playwright functional E2E smoke check")
    qa_p.add_argument("--file", default="", help="Target local HTML file for Playwright smoke check")
    qa_p.add_argument("-f", "--filter", default="", help="Run targeted project test filter")
    qa_p.add_argument("-c", "--change", default="", help="Dispatch sqa-engineer to audit a change and write .agentix/qa/<change>/QA_REPORT.md")
    qa_p.add_argument("-o", "--output", default="", help="Output directory for smoke report")
    qa_p.add_argument("--strict", action="store_true", help="Fail smoke check on dead '#' links as well")
    qa_p.add_argument("--tier", default="balanced", choices=["heavy", "balanced", "fast", "lite"], help="Model tier when dispatching sqa-engineer")

    # Integrate (aliases: merge)
    integrate_p = subparsers.add_parser("integrate", help="Integrate selected or all branches into main (alias: merge)")
    integrate_p.add_argument(
        "branches",
        nargs="*",
        help="Branch name(s) or aliases to merge into main (e.g. all, backend, frontend, lead, dev, or any branch name)",
    )
    integrate_p.add_argument(
        "-b", "--branches",
        dest="branch_flags",
        action="append",
        default=[],
        help="Branch name or alias to merge into main (repeatable or comma-separated)",
    )
    integrate_p.add_argument("-f", "--filter", default="", help="Filter test case or class name during gate check")

    # Archive
    archive_p = subparsers.add_parser("archive", help="Archive a completed OpenSpec change")
    archive_p.add_argument("-c", "--change", required=True, help="Name of the change to archive")

    # Push (aliases: p)
    push_p = subparsers.add_parser("push", help="Commit and push changes to 'dev' branch directly or with optional message (alias: p)")
    push_p.add_argument("positional_message", nargs="?", default="", help="Optional conventional commit message")
    push_p.add_argument("-m", "--message", default="", help="Optional conventional commit message")

    # Pipeline / Auto (aliases: auto)
    pipeline_p = subparsers.add_parser("pipeline", help="Execute full autonomous feature development pipeline (alias: auto)")
    pipeline_p.add_argument("-c", "--change", required=True, help="OpenSpec change name (kebab-case)")
    pipeline_p.add_argument("-p", "--prompt", required=True, help="Detailed feature requirements prompt")
    pipeline_p.add_argument("-f", "--filter", default="", help="Test filter name")
    pipeline_p.add_argument("-u", "--visual-qa-url", default="", help="URL to perform visual QA against (Gate 6)")
    pipeline_p.add_argument("--qa", action="store_true", help="Run optional post-integration SQA Gate (sqa-engineer)")
    pipeline_p.add_argument("--qa-url", default="", help="Optional URL for SQA functional E2E smoke + sqa-engineer gate")
    pipeline_p.add_argument("--micro", action="store_true", default=True, help="Use token-optimized micro-session planner + tiered wave slices (default)")
    pipeline_p.add_argument("--classic", action="store_true", help="Disable micro-sessions and run legacy 2-worker mode")
    pipeline_p.add_argument("--track", default="auto", choices=["auto", "admin", "public"], help="UI track (admin avoids public ui-refactor bloat)")
    pipeline_p.add_argument("--spec", default="", help="Explicit spec file path for micro-session planner")
    pipeline_p.add_argument("--skip-archive", action="store_true", help="Skip OpenSpec archive")
    pipeline_p.add_argument("--push", action="store_true", help="Push to GitHub (disabled by default until /agx-push)")
    pipeline_p.add_argument("--skip-push", action="store_true", help="Skip GitHub push (default behavior)")

    # Micro-Session Pipeline shortcut (agx micro)
    micro_p = subparsers.add_parser("micro", help="Execute token-optimized autonomous micro-session pipeline")
    micro_p.add_argument("-c", "--change", required=True, help="Change or module slug (kebab-case)")
    micro_p.add_argument("-p", "--prompt", required=True, help="Feature or Priority requirement prompt")
    micro_p.add_argument("-f", "--filter", default="", help="Test filter name")
    micro_p.add_argument("-u", "--visual-qa-url", default="", help="Optional URL for Visual QA")
    micro_p.add_argument("--qa", action="store_true", help="Run optional post-integration SQA Gate (sqa-engineer)")
    micro_p.add_argument("--qa-url", default="", help="Optional URL for SQA functional E2E smoke + sqa-engineer gate")
    micro_p.add_argument("--track", default="auto", choices=["auto", "admin", "public"], help="UI track")
    micro_p.add_argument("--spec", default="", help="Explicit spec file path")
    micro_p.add_argument("--skip-archive", action="store_true", help="Skip OpenSpec archive")
    micro_p.add_argument("--push", action="store_true", help="Push to GitHub (disabled by default)")
    micro_p.add_argument("--skip-push", action="store_true", help="Skip GitHub push (default behavior)")

    args = parser.parse_args()

    if args.action == "init":
        should_scaffold = args.scaffold or (
            not args.no_scaffold
            and bool(os.environ.get("AGENTIX_PACKAGE_ROOT"))
            and PACKAGE_DIR != BASE_DIR
        )
        init_orchestration(
            scaffold=should_scaffold,
            include_root_agents=not args.no_root_agents,
            clean=args.clean,
        )

    elif args.action == "tidy":
        tidy_workspace(dry_run=args.dry_run)

    elif args.action == "status" or not args.action:
        show_status()

    elif args.action == "sync":
        sync_worktrees()

    elif args.action == "map":
        generate_codebase_map()

    elif args.action == "specs":
        src = Path(args.source) if getattr(args, "source", "") else None
        split_requirements_specs(source_path=src)

    elif args.action == "dispatch":
        cfg = AGENTS[args.agent]
        wt = cfg["worktree"]
        if not wt.exists():
            print(f"[ERROR] Worktree '{wt}' does not exist.")
            sys.exit(1)

        res = await run_agent_task(
            args.agent,
            args.prompt,
            wt,
            model=args.model,
            effort=args.effort,
            tier=args.tier,
            disable_slash_commands=args.disable_slash_commands,
        )
        print("\n--- Worker Output ---")
        print(res["stdout"])
        if res["stderr"]:
            print("\n--- Errors / Diagnostics ---")
            print(res["stderr"])

    elif args.action == "run-parallel":
        print("[AGENTIX] Spawning concurrent workers in parallel worktrees...")
        tasks = [
            run_agent_task("backend-engineer", args.backend, AGENTS["backend-engineer"]["worktree"], tier=args.tier),
            run_agent_task("frontend-engineer", args.frontend, AGENTS["frontend-engineer"]["worktree"], tier=args.tier),
        ]

        results = await asyncio.gather(*tasks)
        print("\n" + "=" * 70)
        print("  Parallel Worker Execution Complete")
        print("=" * 70)
        for r in results:
            print(f"\n[RESULT: {r['agent'].upper()}] Worktree: {r['worktree']}")
            print(r["stdout"][:500] + ("..." if len(r["stdout"]) > 500 else ""))

    elif args.action == "review":
        review_diffs()

    elif args.action == "self-test":
        run_tests(self_test=True)

    elif args.action == "export":
        fmt = "dir" if args.dir else "zip"
        export_project(output_path=args.output, format_type=fmt)

    elif args.action == "test":
        run_tests(args.filter, self_test=args.self)

    elif args.action == "visual-qa":
        run_visual_qa(url=args.url, file_path=args.file, output_dir=args.output)

    elif args.action == "qa":
        exit_code = 0
        if args.filter:
            exit_code = run_tests(args.filter) or exit_code
        if args.url or args.file or (not args.filter and not args.change):
            smoke_code = run_sqa_smoke(url=args.url, file_path=args.file, output_dir=args.output, strict=args.strict)
            exit_code = smoke_code or exit_code
        if args.change:
            res = await run_sqa_gate(
                change_name=args.change,
                url=args.url,
                test_filter=args.filter,
                tier=args.tier,
            )
            if res.get("returncode", 0) != 0:
                exit_code = res["returncode"]
        if exit_code != 0:
            sys.exit(exit_code)

    elif args.action == "integrate":
        requested_branches = list(args.branches or []) + list(args.branch_flags or [])
        ok = integrate_branches(args.filter, branches=requested_branches or None)
        if not ok:
            sys.exit(1)

    elif args.action == "archive":
        archive_change(args.change)

    elif args.action == "push":
        ok = push_to_github(args.message or args.positional_message)
        if not ok:
            sys.exit(1)

    elif args.action == "pipeline":
        use_micro = (not args.classic) and args.micro
        await run_feature_pipeline(
            change_name=args.change,
            prompt=args.prompt,
            test_filter=args.filter,
            visual_qa_url=args.visual_qa_url,
            run_qa=args.qa,
            qa_url=args.qa_url,
            skip_archive=args.skip_archive,
            skip_push=(not args.push) or args.skip_push,
            micro=use_micro,
            track=args.track,
            spec_file=args.spec,
        )

    elif args.action == "micro":
        await run_micro_pipeline(
            change_name=args.change,
            prompt=args.prompt,
            spec_file=args.spec,
            test_filter=args.filter,
            track=args.track,
            visual_qa_url=args.visual_qa_url,
            run_qa=args.qa,
            qa_url=args.qa_url,
            skip_archive=args.skip_archive,
            skip_push=(not args.push) or args.skip_push,
        )


def main():
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
