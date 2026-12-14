import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "scripts" / "check.py"
SPEC = importlib.util.spec_from_file_location("claude_shell_check", SOURCE)
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)


class FindClaudeTests(unittest.TestCase):
    def test_prefers_path_binary(self):
        with patch.object(check.shutil, "which", return_value="/bin/claude"):
            self.assertEqual(check.find_claude(), "/bin/claude")

    def test_falls_back_to_local_bin(self):
        with tempfile.TemporaryDirectory() as directory:
            candidate = Path(directory) / ".local/bin/claude"
            candidate.parent.mkdir(parents=True)
            candidate.touch()
            with patch.object(check.shutil, "which", return_value=None), patch.object(check.Path, "home", return_value=Path(directory)):
                self.assertEqual(check.find_claude(), str(candidate))

    def test_missing_binary(self):
        with patch.object(check.shutil, "which", return_value=None), patch.object(check.Path, "home", return_value=Path("/nonexistent")):
            self.assertIsNone(check.find_claude())


class SettingsFilesTests(unittest.TestCase):
    def test_config_dir_expansion_and_project_files(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": directory}), patch.object(check.Path, "cwd", return_value=Path(directory) / "project"):
                files = check.settings_files()
            self.assertEqual(files, [Path(directory) / "settings.json", Path(directory) / "settings.local.json", Path(directory) / "project/.claude/settings.json", Path(directory) / "project/.claude/settings.local.json"])

    def test_defaults_to_home_claude_dir(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(check.Path, "home", return_value=Path("/home/test")), patch.object(check.Path, "cwd", return_value=Path("/work")):
            self.assertEqual(check.settings_files()[0], Path("/home/test/.claude/settings.json"))

    def test_deduplicates_identical_config_and_project_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            same = str(Path(directory) / ".claude")
            with patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": same}), patch.object(check.Path, "cwd", return_value=Path(directory)):
                files = check.settings_files()
            self.assertEqual(len(files), 2)


class MainTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.claude = str(Path(self.tmp.name) / "claude")
        self.env = {name: "test-value" for name in check.REQUIRED}
        self.env["ANTHROPIC_API_KEY"] = "secret-test-key"

    def run_main(self, argv=(), env=None, settings=(), run=None, located=True):
        env = self.env if env is None else env
        output = io.StringIO()
        with patch.object(check, "find_claude", return_value=self.claude if located else None), patch.dict(os.environ, env, clear=True), patch.object(check, "settings_files", return_value=list(settings)), patch.object(check.subprocess, "run", side_effect=run or [SimpleNamespace(stdout="1.0", stderr="", returncode=0)]), patch("sys.argv", ["check.py", *argv]), contextlib.redirect_stdout(output):
            result = check.main()
        return result, output.getvalue()

    def test_missing_cli_returns_three(self):
        code, output = self.run_main(located=False)
        self.assertEqual(code, 3)
        self.assertIn("没找到 claude", output)

    def test_version_exception_returns_three(self):
        code, output = self.run_main(run=[OSError("broken")])
        self.assertEqual(code, 3)
        self.assertIn("跑不起来", output)

    def test_version_nonzero_exit_returns_three(self):
        code, output = self.run_main(
            run=[SimpleNamespace(stdout="", stderr="broken cli", returncode=1)])
        self.assertEqual(code, 3)
        self.assertIn("退出码非零", output)
        self.assertNotIn("配置齐全", output)

    def test_no_auth_and_missing_required_returns_two(self):
        code, output = self.run_main(env={})
        self.assertEqual(code, 2)
        self.assertIn("鉴权变量未设置", output)
        for name in check.REQUIRED:
            self.assertIn(name, output)

    def test_whitespace_auth_is_missing_and_auth_values_are_redacted(self):
        env = {name: "ok" for name in check.REQUIRED}
        env["ANTHROPIC_AUTH_TOKEN"] = "  "
        env["ANTHROPIC_API_KEY"] = "secret-test-key"
        code, output = self.run_main(env=env)
        self.assertEqual(code, 0)
        self.assertNotIn("secret-test-key", output)
        self.assertIn("值不打印", output)

    def test_both_auth_variables_conflict(self):
        env = dict(self.env, ANTHROPIC_AUTH_TOKEN="another-secret")
        code, output = self.run_main(env=env)
        self.assertEqual(code, 2)
        self.assertIn("同时存在", output)
        self.assertNotIn("another-secret", output)

    def test_complete_config_returns_zero_and_reports_optional_values(self):
        code, output = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("配置齐全", output)
        self.assertIn("CLAUDE_CODE_AUTO_COMPACT_WINDOW 未设置", output)

    def test_settings_conflict_blocks_ready(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Path(directory) / "settings.json"
            settings.write_text(json.dumps({"env": {"ANTHROPIC_MODEL": "different"}}), encoding="utf-8")
            code, output = self.run_main(settings=[settings])
        self.assertEqual(code, 2)
        self.assertIn("与终端变量冲突", output)

    def test_settings_only_value_is_reported_as_hint(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Path(directory) / "settings.json"
            settings.write_text(json.dumps({"env": {"CLAUDE_CODE_CUSTOM": "local"}}), encoding="utf-8")
            code, output = self.run_main(settings=[settings])
        self.assertEqual(code, 0)
        self.assertIn("只在", output)

    def test_invalid_settings_json_is_reported_without_secret_leak(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Path(directory) / "settings.json"
            settings.write_text("{invalid", encoding="utf-8")
            code, output = self.run_main(settings=[settings])
        self.assertEqual(code, 2)
        self.assertIn("解析失败", output)
        self.assertNotIn("secret-test-key", output)

    def test_smoke_json_success(self):
        response = SimpleNamespace(stdout='{"result":"OK","is_error":false}', stderr="", returncode=0)
        code, output = self.run_main(argv=["--smoke"], run=[SimpleNamespace(stdout="1.0", stderr="", returncode=0), response])
        self.assertEqual(code, 0)
        self.assertIn("冒烟通过", output)

    def test_smoke_rejects_error_and_nonzero_exit(self):
        response = SimpleNamespace(stdout='{"result":"OK","is_error":true}', stderr="failure", returncode=1)
        code, output = self.run_main(argv=["--smoke"], run=[SimpleNamespace(stdout="1.0", stderr="", returncode=0), response])
        self.assertEqual(code, 4)
        self.assertIn("退出码 1", output)

    def test_smoke_timeout_returns_four(self):
        import subprocess
        code, output = self.run_main(argv=["--smoke", "--timeout", "7"], run=[SimpleNamespace(stdout="1.0", stderr="", returncode=0), subprocess.TimeoutExpired("claude", 7)])
        self.assertEqual(code, 4)
        self.assertIn("超时（7s）", output)

    def test_smoke_malformed_json_without_success_marker_should_fail(self):
        response = SimpleNamespace(stdout="not-json but says OK", stderr="", returncode=0)
        code, _ = self.run_main(argv=["--smoke"], run=[SimpleNamespace(stdout="1.0", stderr="", returncode=0), response])
        self.assertEqual(code, 4)

    def test_smoke_failure_hides_raw_response_by_default(self):
        response = SimpleNamespace(stdout="endpoint echoed secret-test-key", stderr="", returncode=1)
        code, output = self.run_main(argv=["--smoke"], run=[SimpleNamespace(stdout="1.0", stderr="", returncode=0), response])
        self.assertEqual(code, 4)
        self.assertNotIn("secret-test-key", output)
        self.assertIn("--smoke-debug", output)

    def test_smoke_failure_shows_raw_response_with_debug_flag(self):
        response = SimpleNamespace(stdout="endpoint echoed secret-test-key", stderr="", returncode=1)
        code, output = self.run_main(argv=["--smoke", "--smoke-debug"], run=[SimpleNamespace(stdout="1.0", stderr="", returncode=0), response])
        self.assertEqual(code, 4)
        self.assertIn("secret-test-key", output)

    def test_settings_json_with_non_object_env_should_be_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Path(directory) / "settings.json"
            settings.write_text('{"env": null}', encoding="utf-8")
            try:
                code, output = self.run_main(settings=[settings])
            except (AttributeError, TypeError):
                code, output = -1, ""
        self.assertEqual(code, 2)
        self.assertIn("解析失败", output)

if __name__ == "__main__":
    unittest.main()
