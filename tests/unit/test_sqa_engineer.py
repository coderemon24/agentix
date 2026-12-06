import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR / "scripts"))

import agx


class TestSqaEngineerSetup(unittest.TestCase):
    def test_sqa_agent_and_skill_exist_with_valid_frontmatter(self):
        agent_file = ROOT_DIR / ".agents" / "agents" / "sqa-engineer.md"
        skill_file = ROOT_DIR / ".agents" / "skills" / "sqa-engineering" / "SKILL.md"
        self.assertTrue(agent_file.exists(), "Missing .agents/agents/sqa-engineer.md")
        self.assertTrue(skill_file.exists(), "Missing .agents/skills/sqa-engineering/SKILL.md")

        agent_text = agent_file.read_text(encoding="utf-8")
        self.assertTrue(agent_text.startswith("---"))
        self.assertIn("name: sqa-engineer", agent_text)
        self.assertIn("subagent: true", agent_text)
        self.assertIn("mainAgent: true", agent_text)
        self.assertIn("model: inherit", agent_text)

        skill_text = skill_file.read_text(encoding="utf-8")
        self.assertTrue(skill_text.startswith("---"))
        self.assertIn("name: sqa-engineering", skill_text)

        refs_dir = ROOT_DIR / ".agents" / "skills" / "sqa-engineering" / "references"
        for ref in ("test-matrix-template.md", "adversarial-checklist.md", "qa-report-template.md"):
            self.assertTrue((refs_dir / ref).exists(), f"Missing reference {ref}")

    def test_agx_registers_sqa_agent_and_qa_cli(self):
        self.assertIn("sqa-engineer", agx.AGENTS)
        self.assertEqual(agx.AGENTS["sqa-engineer"]["branch"], "main")

        normalized = agx.normalize_argv(["agx", "sqa", "-u", "http://127.0.0.1:8000"])
        self.assertEqual(normalized[1], "qa")

        res_help = subprocess.run(
            [sys.executable, str(ROOT_DIR / "scripts" / "agx.py"), "qa", "--help"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(res_help.returncode, 0, res_help.stderr)
        self.assertIn("--change", res_help.stdout)
        self.assertIn("--strict", res_help.stdout)

        res_dispatch = subprocess.run(
            [sys.executable, str(ROOT_DIR / "scripts" / "agx.py"), "dispatch", "--help"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(res_dispatch.returncode, 0, res_dispatch.stderr)
        self.assertIn("sqa-engineer", res_dispatch.stdout)

    def test_cross_agent_files_reference_sqa(self):
        checks = {
            ROOT_DIR / "AGENTS.md": "SQA Engineer",
            ROOT_DIR / "CLAUDE.md": "sqa-engineer",
            ROOT_DIR / ".cursor" / "rules" / "agentix.mdc": "sqa-engineer",
            ROOT_DIR / ".windsurfrules": "agx qa",
            ROOT_DIR / ".github" / "copilot-instructions.md": "sqa-engineer",
            ROOT_DIR / "DOCUMENTATION.md": "agx qa",
        }
        for path, needle in checks.items():
            content = path.read_text(encoding="utf-8")
            self.assertIn(needle, content, f"{path} should mention {needle}")

    def test_e2e_smoke_script_runs_on_fixture(self):
        fixture = ROOT_DIR / "tests" / "visual-qa" / "fixtures" / "sample-page.html"
        script = ROOT_DIR / "tests" / "qa" / "e2e-smoke.js"
        self.assertTrue(fixture.exists())
        self.assertTrue(script.exists())

        with tempfile.TemporaryDirectory() as tmpdir:
            res = subprocess.run(
                [
                    "node",
                    str(script),
                    f"--file={fixture}",
                    f"--output={tmpdir}",
                ],
                cwd=str(ROOT_DIR),
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(res.returncode, 0, res.stdout + "\n" + res.stderr)
            report_file = Path(tmpdir) / "smoke-report.json"
            self.assertTrue(report_file.exists())
            data = json.loads(report_file.read_text(encoding="utf-8"))
            self.assertTrue(data["passed"])
            self.assertEqual(len(data["viewports"]), 2)


if __name__ == "__main__":
    unittest.main()
