"""
Unit tests for token-optimized micro-session orchestration, model tiering,
commit validation, codebase map generation, and spec splitting.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS_DIR = Path(__file__).resolve().parent.parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import agx


class TestMicroSessionsAndTiers(unittest.TestCase):
    """Test micro-session helpers pulled into Agentix."""

    def test_resolve_model_settings_from_tier_and_override(self):
        model, effort = agx.resolve_model_settings(tier="fast")
        self.assertEqual(model, "gemini-3.8-flash-high")
        self.assertEqual(effort, "medium")

        model_ov, effort_ov = agx.resolve_model_settings(tier="fast", model="custom-model", effort="high")
        self.assertEqual(model_ov, "custom-model")
        self.assertEqual(effort_ov, "high")

    def test_detect_ui_track(self):
        self.assertEqual(agx.detect_ui_track("p03-categories-menus", "Admin CRUD for categories"), "admin")
        self.assertEqual(agx.detect_ui_track("homepage-hero", "Public landing hero section"), "public")

    def test_validate_commit_message(self):
        valid = agx.validate_commit_message("feat(categories): add nested category manager and tests")
        self.assertTrue(valid.startswith("feat(categories):"))

        with self.assertRaises(ValueError):
            agx.validate_commit_message("wip")

        with self.assertRaises(ValueError):
            agx.validate_commit_message("feat(ui): fix")

    def test_parse_planner_output_handles_json_and_fallback(self):
        fenced = '```json\n{"track":"admin","test_filter":"CatTest","contract":{"tables":["categories"]},"slices":[{"id":"s1","agent":"backend-engineer","tier":"fast","depends_on":[],"files_allowlist":["app/"],"prompt":"Do s1"}]}\n```'
        parsed = agx.parse_planner_output(fenced, "categories", "Build categories", "admin")
        self.assertEqual(parsed["test_filter"], "CatTest")
        self.assertEqual(len(parsed["slices"]), 1)

        fallback = agx.parse_planner_output("not json at all", "categories-crud", "Build categories", "admin")
        self.assertEqual(fallback["test_filter"], "CategoriesCrudTest")
        self.assertEqual(len(fallback["slices"]), 3)

    def test_generate_codebase_map_and_split_specs(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = Path(tmp_dir)
            (tmp / "app" / "Models").mkdir(parents=True)
            (tmp / "app" / "Models" / "Article.php").write_text("<?php\n", encoding="utf-8")
            (tmp / "database" / "migrations").mkdir(parents=True)
            (tmp / "database" / "migrations" / "2026_01_01_create_articles_table.php").write_text(
                "Schema::create('articles', function () {});", encoding="utf-8"
            )
            req = tmp / "PROJECT_REQUIREMENTS.md"
            req.write_text(
                "### Priority 1: Users & RBAC\nDetails 1\n### Priority 3: Categories\nDetails 3\n",
                encoding="utf-8",
            )

            with patch.object(agx, "BASE_DIR", tmp):
                map_path = agx.generate_codebase_map(output_path=tmp / ".agentix" / "CODEBASE_MAP.md")
                self.assertTrue(map_path.exists())
                map_text = map_path.read_text(encoding="utf-8")
                self.assertIn("`articles`", map_text)
                self.assertIn("Article", map_text)

                specs = agx.split_requirements_specs(source_path=req, output_dir=tmp / ".agentix" / "specs")
                names = {p.name for p in specs}
                self.assertIn("p01-users-rbac-audit.md", names)
                self.assertIn("p03-categories-menus.md", names)
                self.assertIn("README.md", names)

    def test_enrich_admin_and_micro_slice_prompts(self):
        admin_prompt = agx.enrich_admin_frontend_prompt("Build category index", "p03-categories")
        self.assertIn("@extends('layouts.admin')", admin_prompt)
        self.assertIn("DO NOT scan public portal views", admin_prompt)

        slice_prompt = agx.enrich_micro_slice_prompt(
            {"id": "slice-1", "agent": "backend-engineer", "files_allowlist": ["app/Models/"], "prompt": "Create model"},
            Path("slices.json"),
            {"tables": ["categories"]},
            "p03-categories",
            track="admin",
        )
        self.assertIn("MICRO-SESSION SLICE: slice-1", slice_prompt)
        self.assertIn("NEVER run `git add`", slice_prompt)


if __name__ == "__main__":
    unittest.main()
