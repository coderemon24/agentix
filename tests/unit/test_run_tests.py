"""Tests for project test-suite selection."""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

SCRIPTS_DIR = Path(__file__).resolve().parent.parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import agx


class TestRunTests(unittest.TestCase):
    def test_skips_laravel_tests_when_artisan_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            project_dir = Path(tmp_dir)
            with patch.object(agx, "BASE_DIR", project_dir), patch.object(agx, "run_cmd") as run_cmd:
                self.assertEqual(agx.run_tests(), 0)

            run_cmd.assert_not_called()

    def test_runs_filtered_laravel_tests_when_artisan_exists(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            project_dir = Path(tmp_dir)
            (project_dir / "artisan").touch()
            with patch.object(agx, "BASE_DIR", project_dir), patch.object(
                agx, "run_cmd", return_value=SimpleNamespace(returncode=0)
            ) as run_cmd:
                self.assertEqual(agx.run_tests("ExampleTest"), 0)

            run_cmd.assert_called_once_with(
                "php artisan test --filter=ExampleTest",
                cwd=project_dir,
                capture=False,
            )

    def test_returns_laravel_test_failure_when_artisan_tests_fail(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            project_dir = Path(tmp_dir)
            (project_dir / "artisan").touch()
            with patch.object(agx, "BASE_DIR", project_dir), patch.object(
                agx, "run_cmd", return_value=SimpleNamespace(returncode=1)
            ):
                self.assertEqual(agx.run_tests(), 1)


if __name__ == "__main__":
    unittest.main()
