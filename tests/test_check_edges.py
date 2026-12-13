import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[1] / "scripts/check.py"
spec = importlib.util.spec_from_file_location("shell_check", SRC)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class ShellCheckEdgeTests(unittest.TestCase):
    def test_settings_files_ignores_absent_home_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict("os.environ", {"HOME": tmp, "CLAUDE_CONFIG_DIR": tmp}), patch("pathlib.Path.cwd", return_value=Path(tmp) / "project"):
                self.assertEqual(check.settings_files(), [Path(tmp) / "settings.json", Path(tmp) / "settings.local.json", Path(tmp) / "project/.claude/settings.json", Path(tmp) / "project/.claude/settings.local.json"])

    def test_find_claude_returns_none_when_not_installed(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(check.shutil, "which", return_value=None), patch.object(check.Path, "home", return_value=Path(tmp)):
            self.assertIsNone(check.find_claude())
