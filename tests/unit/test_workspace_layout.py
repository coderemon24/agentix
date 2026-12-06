"""
Unit & CLI tests for npm-based organized workspace scaffolding and legacy tidy.
"""
import os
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


class TestOrganizedWorkspace(unittest.TestCase):
    """Verify clean .agentix/ installation layout and legacy cleanup."""

    def test_scaffold_workspace_keeps_project_root_clean(self):
        pkg_root = Path(__file__).resolve().parent.parent.parent
        with tempfile.TemporaryDirectory() as tmp_dir:
            proj = Path(tmp_dir) / "sample-app"
            proj.mkdir(parents=True)

            with patch.object(agx, "PACKAGE_DIR", pkg_root), patch.object(agx, "BASE_DIR", proj):
                agx.scaffold_workspace(include_root_agents=True)

            # Organized folders exist
            self.assertTrue((proj / ".agentix" / "docs" / "DOCUMENTATION.md").exists())
            self.assertTrue((proj / ".agentix" / "docs" / "ui-refactor.md").exists())
            self.assertTrue((proj / ".agentix" / ".gitignore").exists())
            self.assertTrue((proj / ".agents" / "agents" / "backend-engineer.md").exists())
            self.assertTrue((proj / ".claude" / "CLAUDE.md").exists())
            self.assertTrue((proj / ".cursor" / "rules" / "agentix.mdc").exists())
            self.assertTrue((proj / ".windsurf" / "rules" / "agentix.md").exists())
            self.assertTrue((proj / ".github" / "copilot-instructions.md").exists())
            self.assertTrue((proj / "AGENTS.md").exists())

            # Scattered root clutter must NOT exist
            for cluttered in (
                "agx", "agx.cmd", "agentix", "agentix.cmd",
                "DOCUMENTATION.md", "USER_MANUAL.md", "CONVENTIONS.md", "UI-Mandatory.md",
                "ui-refactor.md", "gitcommit.md", "CLAUDE.md",
                ".cursorrules", ".windsurfrules", ".orchestrator.json",
                "scripts", "tests",
            ):
                self.assertFalse((proj / cluttered).exists(), f"Root clutter should not exist: {cluttered}")

    def test_tidy_workspace_organizes_legacy_scattered_files(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            proj = Path(tmp_dir) / "legacy-app"
            proj.mkdir(parents=True)

            # Simulate old messy install
            (proj / "DOCUMENTATION.md").write_text("# Docs", encoding="utf-8")
            (proj / "USER_MANUAL.md").write_text("# Manual", encoding="utf-8")
            (proj / "ui-refactor.md").write_text("# Refactor", encoding="utf-8")
            (proj / "CLAUDE.md").write_text("# Claude", encoding="utf-8")
            (proj / ".cursorrules").write_text("# Cursor", encoding="utf-8")
            (proj / ".windsurfrules").write_text("# Windsurf", encoding="utf-8")
            (proj / ".orchestrator.json").write_text('{"project_name":"Legacy"}', encoding="utf-8")
            (proj / "agx.cmd").write_text("@echo off", encoding="utf-8")
            (proj / "scripts").mkdir()
            (proj / "scripts" / "agx.py").write_text("# old", encoding="utf-8")
            (proj / "tests" / "visual-qa" / "screenshots").mkdir(parents=True)
            (proj / "tests" / "visual-qa" / "screenshots" / "home.png").write_bytes(b"png")

            with patch.object(agx, "BASE_DIR", proj):
                ok = agx.tidy_workspace(dry_run=False)
                self.assertTrue(ok)

            self.assertTrue((proj / ".agentix" / "config.json").exists())
            self.assertTrue((proj / ".agentix" / "docs" / "DOCUMENTATION.md").exists())
            self.assertTrue((proj / ".agentix" / "docs" / "USER_MANUAL.md").exists())
            self.assertTrue((proj / ".agentix" / "docs" / "ui-refactor.md").exists())
            self.assertTrue((proj / ".agentix" / "visual-qa" / "screenshots" / "home.png").exists())
            self.assertTrue((proj / ".claude" / "CLAUDE.md").exists())
            self.assertTrue((proj / ".cursor" / "rules" / "agentix.mdc").exists())
            self.assertTrue((proj / ".windsurf" / "rules" / "agentix.md").exists())

            self.assertFalse((proj / "DOCUMENTATION.md").exists())
            self.assertFalse((proj / "USER_MANUAL.md").exists())
            self.assertFalse((proj / ".orchestrator.json").exists())
            self.assertFalse((proj / "agx.cmd").exists())
            self.assertFalse((proj / "scripts").exists())
            self.assertFalse((proj / "tests").exists())

    def test_npm_bin_agx_js_targets_cwd_on_init(self):
        pkg_root = Path(__file__).resolve().parent.parent.parent
        bin_js = pkg_root / "bin" / "agx.js"
        with tempfile.TemporaryDirectory() as tmp_dir:
            proj = Path(tmp_dir) / "npm-target-app"
            proj.mkdir(parents=True)
            subprocess.run(["git", "init"], cwd=proj, capture_output=True, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=proj, capture_output=True, check=True)
            subprocess.run(["git", "config", "user.email", "t@t.local"], cwd=proj, capture_output=True, check=True)
            (proj / "README.md").write_text("# App", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=proj, capture_output=True, check=True)
            subprocess.run(["git", "commit", "-m", "chore: init"], cwd=proj, capture_output=True, check=True)

            res = subprocess.run(
                ["node", str(bin_js), "init"],
                cwd=proj,
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, res.stderr or res.stdout)
            self.assertTrue((proj / ".agentix" / "config.json").exists())
            self.assertTrue((proj / ".agentix" / "docs" / "DOCUMENTATION.md").exists())
            self.assertTrue((proj / ".agents" / "agents" / "backend-engineer.md").exists())
            self.assertFalse((proj / "agx.cmd").exists())
            self.assertFalse((proj / "USER_MANUAL.md").exists())


if __name__ == "__main__":
    unittest.main()
