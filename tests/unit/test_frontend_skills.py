"""
Unit tests for installed frontend design skills (hallmark, design-taste-frontend, impeccable, unslop)
and cross-agent (Antigravity + multi-agent) compatibility.
"""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import agx

EXPECTED_FRONTEND_SKILLS = (
    "hallmark",
    "design-taste-frontend",
    "impeccable",
    "unslop",
)


def parse_skill_frontmatter(skill_md: Path) -> dict:
    """Parse leading YAML frontmatter keys from SKILL.md without external dependencies."""
    text = skill_md.read_text(encoding="utf-8")
    match = re.match(r"^---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.DOTALL)
    if not match:
        return {}
    block = match.group(1)
    result = {}
    name_m = re.search(r"(?m)^name:\s*(.+?)\s*$", block)
    if name_m:
        result["name"] = name_m.group(1).strip().strip("'\"")
    desc_m = re.search(r"(?m)^description:\s*(.+)$", block)
    if desc_m:
        result["description"] = desc_m.group(1).strip()
    return result


class TestFrontendSkills(unittest.TestCase):
    """Verify Antigravity and cross-agent frontend design skill integration."""

    def test_all_frontend_skills_exist_with_valid_antigravity_frontmatter(self):
        skills_dir = REPO_ROOT / ".agents" / "skills"
        for skill_name in EXPECTED_FRONTEND_SKILLS:
            folder = skills_dir / skill_name
            skill_md = folder / "SKILL.md"
            license_file = folder / "LICENSE"

            self.assertTrue(folder.is_dir(), f"Missing skill directory: {folder}")
            self.assertTrue(skill_md.is_file(), f"Missing SKILL.md: {skill_md}")
            self.assertTrue(license_file.is_file(), f"Missing LICENSE: {license_file}")

            fm = parse_skill_frontmatter(skill_md)
            self.assertEqual(
                fm.get("name"),
                skill_name,
                f"Skill frontmatter name mismatch in {skill_md}",
            )
            self.assertTrue(
                bool(fm.get("description")),
                f"Missing description in {skill_md}",
            )

    def test_frontend_engineer_and_multi_agent_rules_reference_skills(self):
        frontend_agent = (REPO_ROOT / ".agents" / "agents" / "frontend-engineer.md").read_text(encoding="utf-8")
        for skill_name in EXPECTED_FRONTEND_SKILLS:
            self.assertIn(skill_name, frontend_agent)

        for cfg_rel in (
            "AGENTS.md",
            "CLAUDE.md",
            ".cursor/rules/agentix.mdc",
            ".windsurfrules",
            ".github/copilot-instructions.md",
        ):
            content = (REPO_ROOT / cfg_rel).read_text(encoding="utf-8")
            self.assertIn(".agents/skills/", content, f"{cfg_rel} must point to .agents/skills/")
            for skill_name in ("impeccable", "hallmark", "design-taste-frontend"):
                self.assertIn(skill_name, content, f"{cfg_rel} missing {skill_name}")

    def test_agx_prompts_and_scaffold_include_frontend_skills(self):
        public_prompt = agx.enrich_frontend_prompt("Build landing page hero", "landing", track="public")
        for skill_name in ("impeccable", "hallmark", "design-taste-frontend", "unslop"):
            self.assertIn(skill_name, public_prompt)

        slice_prompt = agx.enrich_micro_slice_prompt(
            {"id": "slice-ui", "agent": "frontend-engineer", "prompt": "Build landing view"},
            Path(".agentix/plans/landing/contract.json"),
            {"routes": []},
            "landing",
            track="public",
        )
        for skill_name in ("impeccable", "hallmark", "design-taste-frontend", "unslop"):
            self.assertIn(skill_name, slice_prompt)

        with tempfile.TemporaryDirectory() as tmp_dir:
            proj = Path(tmp_dir) / "target-app"
            proj.mkdir(parents=True)
            with patch.object(agx, "PACKAGE_DIR", REPO_ROOT), patch.object(agx, "BASE_DIR", proj):
                agx.scaffold_workspace(include_root_agents=True)

            for skill_name in EXPECTED_FRONTEND_SKILLS:
                self.assertTrue((proj / ".agents" / "skills" / skill_name / "SKILL.md").is_file())

    def test_installed_skill_cli_helpers_are_present_and_runnable(self):
        skills_dir = REPO_ROOT / ".agents" / "skills"
        self.assertTrue((skills_dir / "impeccable" / "scripts" / "impeccable").is_file())
        self.assertTrue((skills_dir / "impeccable" / "scripts" / "impeccable.cmd").is_file())

        sloplint = skills_dir / "hallmark" / "scripts" / "sloplint.mjs"
        start_mjs = skills_dir / "design-taste-frontend" / "scripts" / "start.mjs"
        self.assertTrue(sloplint.is_file())
        self.assertTrue(start_mjs.is_file())

        res_h = subprocess.run(["node", str(sloplint), "--help"], capture_output=True, text=True, timeout=15)
        self.assertIn("sloplint.mjs", res_h.stdout + res_h.stderr)

        res_t = subprocess.run(["node", str(start_mjs), "--help"], capture_output=True, text=True, timeout=15)
        self.assertIn("start.mjs", res_t.stdout + res_t.stderr)


if __name__ == "__main__":
    unittest.main()
