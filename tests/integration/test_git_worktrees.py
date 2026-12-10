"""
Integration tests for Git Worktree lifecycle and multi-agent branch orchestration.
Executes against an isolated, temporary Git sandbox without touching workspace state.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS_DIR = Path(__file__).resolve().parent.parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import agx


class TestGitWorktreesIntegration(unittest.TestCase):
    """Hermetic Git integration test suite in temporary sandbox."""

    def setUp(self):
        # Create temporary root for sandbox
        self.test_dir = tempfile.mkdtemp(prefix="agentix_test_")
        self.root_path = Path(self.test_dir) / "repo-root"
        self.root_path.mkdir(parents=True, exist_ok=True)

        # Configure git identity in sandbox
        subprocess.run(["git", "init"], cwd=self.root_path, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.name", "Agentix Test"], cwd=self.root_path, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.email", "test@agentix.local"], cwd=self.root_path, capture_output=True, check=True)

        # Ensure initial commit exists on 'main'
        readme_file = self.root_path / "README.md"
        readme_file.write_text("# Test Repo Root\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.root_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "chore: initial sandbox commit"], cwd=self.root_path, capture_output=True, check=True)

        # Ensure branch is named 'main'
        subprocess.run(["git", "branch", "-M", "main"], cwd=self.root_path, capture_output=True, check=True)

        # Define worktree paths
        self.lead_wt = Path(self.test_dir) / "worktrees" / "lead"
        self.backend_wt = Path(self.test_dir) / "worktrees" / "backend"
        self.frontend_wt = Path(self.test_dir) / "worktrees" / "frontend"

        self.mock_worktrees = {
            "lead": self.lead_wt,
            "backend": self.backend_wt,
            "frontend": self.frontend_wt,
            "main": self.root_path,
        }

        self.mock_agents = {
            "backend-engineer": {
                "role": "backend-engineer",
                "worktree": self.backend_wt,
                "branch": "agent/backend",
            },
            "frontend-engineer": {
                "role": "frontend-engineer",
                "worktree": self.frontend_wt,
                "branch": "agent/frontend",
            },
            "team-lead": {
                "role": "team-lead",
                "worktree": self.lead_wt,
                "branch": "orchestration/lead",
            },
            "design-engineer": {
                "role": "design-engineer",
                "worktree": self.root_path,
                "branch": "main",
            },
            "visual-qa": {
                "role": "visual-qa",
                "worktree": self.root_path,
                "branch": "main",
            },
        }

        self.mock_config_file = self.root_path / ".orchestrator.json"

        # Apply patches
        self.patchers = [
            patch.object(agx, "BASE_DIR", self.root_path),
            patch.object(agx, "WORKTREES", self.mock_worktrees),
            patch.object(agx, "AGENTS", self.mock_agents),
            patch.object(agx, "CONFIG_FILE", self.mock_config_file),
            patch.object(agx, "PROJECT_NAME", "TestSandbox"),
        ]
        for p in self.patchers:
            p.start()

    def tearDown(self):
        for p in reversed(self.patchers):
            p.stop()
        # Clean up sandbox directory
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_init_orchestration_creates_worktrees_and_config(self):
        agx.init_orchestration()

        # Check that worktree directories exist
        self.assertTrue(self.lead_wt.exists(), "Lead worktree was not created")
        self.assertTrue(self.backend_wt.exists(), "Backend worktree was not created")
        self.assertTrue(self.frontend_wt.exists(), "Frontend worktree was not created")

        # Check branches are assigned correctly
        lead_branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=self.lead_wt, capture_output=True, text=True).stdout.strip()
        backend_branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=self.backend_wt, capture_output=True, text=True).stdout.strip()
        frontend_branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=self.frontend_wt, capture_output=True, text=True).stdout.strip()

        self.assertEqual(lead_branch, "orchestration/lead")
        self.assertEqual(backend_branch, "agent/backend")
        self.assertEqual(frontend_branch, "agent/frontend")

        # Check configuration file was created
        self.assertTrue(self.mock_config_file.exists(), ".orchestrator.json was not created")
        with open(self.mock_config_file, "r", encoding="utf-8") as f:
            cfg = json.load(f)
            self.assertEqual(cfg["project_name"], "TestSandbox")
            self.assertEqual(cfg["worktrees"]["backend"], str(self.backend_wt))

    def test_show_status_detects_clean_and_dirty_states(self):
        agx.init_orchestration()

        # Initially all worktrees should be clean
        backend_status = subprocess.run(["git", "status", "-s"], cwd=self.backend_wt, capture_output=True, text=True).stdout.strip()
        self.assertEqual(backend_status, "")

        # Modify a file in backend worktree (make it dirty)
        dirty_file = self.backend_wt / "test_api.php"
        dirty_file.write_text("<?php // new change", encoding="utf-8")

        backend_status_dirty = subprocess.run(["git", "status", "-s"], cwd=self.backend_wt, capture_output=True, text=True).stdout.strip()
        self.assertIn("test_api.php", backend_status_dirty)

    def test_sync_worktrees_propagates_main_commits(self):
        agx.init_orchestration()

        # Commit a new file to main
        new_feature = self.root_path / "SHARED_CONTRACT.md"
        new_feature.write_text("# Contracts", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.root_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat: add shared contract"], cwd=self.root_path, capture_output=True, check=True)

        # Before sync, backend worktree should not have SHARED_CONTRACT.md
        self.assertFalse((self.backend_wt / "SHARED_CONTRACT.md").exists())

        # Execute sync
        agx.sync_worktrees()

        # After sync, SHARED_CONTRACT.md should be merged into backend worktree
        self.assertTrue((self.backend_wt / "SHARED_CONTRACT.md").exists())

    def test_integrate_branches_merges_worker_commits_into_main(self):
        agx.init_orchestration()

        # 1. Backend commit
        be_file = self.backend_wt / "api.php"
        be_file.write_text("<?php echo 'backend ok';", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.backend_wt, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat(backend): add api"], cwd=self.backend_wt, capture_output=True, check=True)

        # 2. Frontend commit
        fe_file = self.frontend_wt / "view.html"
        fe_file.write_text("<h1>Frontend View</h1>", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.frontend_wt, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat(frontend): add view"], cwd=self.frontend_wt, capture_output=True, check=True)

        # Integrate with mocked test runner passing (exit code 0)
        with patch.object(agx, "run_tests", return_value=0):
            success = agx.integrate_branches(test_filter="test")
            self.assertTrue(success)

        # Check both files now exist on main
        self.assertTrue((self.root_path / "api.php").exists(), "api.php was not merged to main")
        self.assertTrue((self.root_path / "view.html").exists(), "view.html was not merged to main")

        # Verify git log on main shows merge commits
        log_out = subprocess.run(["git", "log", "--oneline", "-n", "5"], cwd=self.root_path, capture_output=True, text=True).stdout
        self.assertIn("feat(backend): integrate verified backend changes", log_out)
        self.assertIn("feat(frontend): integrate verified frontend changes", log_out)

    def test_integrate_branches_aborts_backend_merge_conflict(self):
        agx.init_orchestration()

        backend_readme = self.backend_wt / "README.md"
        backend_readme.write_text("# Backend version\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=self.backend_wt, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat(backend): change readme"], cwd=self.backend_wt, capture_output=True, check=True)

        main_readme = self.root_path / "README.md"
        main_readme.write_text("# Main version\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=self.root_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "docs: change readme"], cwd=self.root_path, capture_output=True, check=True)
        main_commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.root_path, capture_output=True, text=True, check=True
        ).stdout.strip()

        self.assertFalse(agx.integrate_branches())
        self.assertEqual(
            subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root_path, capture_output=True, text=True).stdout.strip(),
            main_commit,
        )
        self.assertEqual(
            subprocess.run(
                ["git", "status", "--porcelain", "--untracked-files=no"],
                cwd=self.root_path,
                capture_output=True,
                text=True,
            ).stdout.strip(),
            "",
        )
        self.assertFalse((self.root_path / ".git" / "MERGE_HEAD").exists())

    def test_integrate_branches_rolls_back_backend_after_frontend_conflict(self):
        agx.init_orchestration()

        backend_file = self.backend_wt / "api.php"
        backend_file.write_text("<?php echo 'backend ok';", encoding="utf-8")
        subprocess.run(["git", "add", "api.php"], cwd=self.backend_wt, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat(backend): add api"], cwd=self.backend_wt, capture_output=True, check=True)

        frontend_readme = self.frontend_wt / "README.md"
        frontend_readme.write_text("# Frontend version\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=self.frontend_wt, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat(frontend): change readme"], cwd=self.frontend_wt, capture_output=True, check=True)

        main_readme = self.root_path / "README.md"
        main_readme.write_text("# Main version\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=self.root_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "docs: change readme"], cwd=self.root_path, capture_output=True, check=True)
        main_commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.root_path, capture_output=True, text=True, check=True
        ).stdout.strip()

        self.assertFalse(agx.integrate_branches())
        self.assertEqual(
            subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root_path, capture_output=True, text=True).stdout.strip(),
            main_commit,
        )
        self.assertFalse((self.root_path / "api.php").exists())
        self.assertEqual(
            subprocess.run(
                ["git", "status", "--porcelain", "--untracked-files=no"],
                cwd=self.root_path,
                capture_output=True,
                text=True,
            ).stdout.strip(),
            "",
        )
        self.assertFalse((self.root_path / ".git" / "MERGE_HEAD").exists())

    def test_push_commits_and_pushes_worker_branches_then_merge_integrates_to_main(self):
        bare_remote = Path(self.test_dir) / "origin.git"
        subprocess.run(["git", "init", "--bare", str(bare_remote)], capture_output=True, check=True)
        subprocess.run(["git", "remote", "add", "origin", str(bare_remote)], cwd=self.root_path, capture_output=True, check=True)

        agx.init_orchestration()

        # Dirty backend and frontend worktrees (uncommitted)
        (self.backend_wt / "service.php").write_text("<?php // backend service", encoding="utf-8")
        (self.frontend_wt / "view.blade.php").write_text("<div>frontend view</div>", encoding="utf-8")

        self.assertTrue(agx.push_to_github())

        # Both worker branches should now exist on origin with their own commits
        remote_heads = subprocess.run(
            ["git", "ls-remote", "--heads", str(bare_remote)],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        self.assertIn("refs/heads/agent/backend", remote_heads)
        self.assertIn("refs/heads/agent/frontend", remote_heads)

        # Now agx merge integrates all branches into main and pushes origin/main
        with patch.object(agx, "run_tests", return_value=0):
            self.assertTrue(agx.integrate_branches())

        self.assertTrue((self.root_path / "service.php").exists())
        self.assertTrue((self.root_path / "view.blade.php").exists())
        remote_heads_after = subprocess.run(
            ["git", "ls-remote", "--heads", str(bare_remote)],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        self.assertIn("refs/heads/main", remote_heads_after)

    def test_integrate_selected_branches_only_merges_specified_targets(self):
        agx.init_orchestration()

        # Commit on backend
        (self.backend_wt / "only_backend.php").write_text("<?php // backend", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.backend_wt, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat(backend): add backend only"], cwd=self.backend_wt, capture_output=True, check=True)

        # Commit on frontend
        (self.frontend_wt / "only_frontend.html").write_text("<div>frontend</div>", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.frontend_wt, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat(frontend): add frontend only"], cwd=self.frontend_wt, capture_output=True, check=True)

        # Custom feature branch
        subprocess.run(["git", "checkout", "-b", "feature/billing", "main"], cwd=self.root_path, capture_output=True, check=True)
        (self.root_path / "billing.txt").write_text("billing", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.root_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat(billing): add billing"], cwd=self.root_path, capture_output=True, check=True)
        subprocess.run(["git", "checkout", "main"], cwd=self.root_path, capture_output=True, check=True)

        # Merge ONLY backend and feature/billing
        with patch.object(agx, "run_tests", return_value=0):
            self.assertTrue(agx.integrate_branches(branches=["backend", "feature/billing"]))

        self.assertTrue((self.root_path / "only_backend.php").exists())
        self.assertTrue((self.root_path / "billing.txt").exists())
        self.assertFalse((self.root_path / "only_frontend.html").exists(), "frontend should NOT have been merged")

    def test_integrate_all_merges_every_local_branch_including_custom_branches(self):
        agx.init_orchestration()

        (self.backend_wt / "b.php").write_text("<?php", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.backend_wt, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat(backend): add b"], cwd=self.backend_wt, capture_output=True, check=True)

        (self.frontend_wt / "f.html").write_text("<p>f</p>", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.frontend_wt, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat(frontend): add f"], cwd=self.frontend_wt, capture_output=True, check=True)

        subprocess.run(["git", "checkout", "-b", "feature/custom", "main"], cwd=self.root_path, capture_output=True, check=True)
        (self.root_path / "custom.txt").write_text("custom", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.root_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat(custom): add custom"], cwd=self.root_path, capture_output=True, check=True)
        subprocess.run(["git", "checkout", "main"], cwd=self.root_path, capture_output=True, check=True)

        with patch.object(agx, "run_tests", return_value=0):
            self.assertTrue(agx.integrate_branches(branches=["all"]))

        self.assertTrue((self.root_path / "b.php").exists())
        self.assertTrue((self.root_path / "f.html").exists())
        self.assertTrue((self.root_path / "custom.txt").exists())

    def test_integrate_rejects_unknown_or_self_target_branch(self):
        agx.init_orchestration()
        start_head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.root_path, capture_output=True, text=True, check=True
        ).stdout.strip()

        self.assertFalse(agx.integrate_branches(branches=["does-not-exist"]))
        self.assertFalse(agx.integrate_branches(branches=["main"]))
        end_head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.root_path, capture_output=True, text=True, check=True
        ).stdout.strip()
        self.assertEqual(start_head, end_head)


if __name__ == "__main__":
    unittest.main()
