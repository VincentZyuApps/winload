# Verifies the installed and module entry points without opening the TUI.
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from winload.diagnostics import _display_version, get_version


class EntrypointTests(unittest.TestCase):
    def test_installed_prerelease_version_uses_project_spelling(self):
        self.assertEqual(_display_version("0.2.4b2"), "0.2.4-beta.2")

    def test_source_version_ignores_stale_installed_metadata(self):
        with patch("winload.diagnostics.get_pkg_version", return_value="0.2.3b5"):
            self.assertEqual(get_version(), "0.2.4-beta.2")

    def test_python_module_version(self):
        python_root = Path(__file__).resolve().parents[1]
        env = os.environ.copy()
        env["PYTHONPATH"] = str(python_root / "src")
        result = subprocess.run(
            [sys.executable, "-m", "winload", "--version"],
            cwd=python_root,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("winload 0.2.4-beta.2 (Python edition)", result.stdout)


if __name__ == "__main__":
    unittest.main()
