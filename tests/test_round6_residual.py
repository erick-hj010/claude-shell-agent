"""round6 审查回归：settings 空值覆盖、冒烟精确匹配、timeout 校验、可选项 settings 口径。
"""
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
SPEC = importlib.util.spec_from_file_location("claude_shell_check_round6", SOURCE)
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)

VERSION = SimpleNamespace(stdout="1.0", stderr="", returncode=0)


class Round6Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.claude = str(Path(self.tmp.name) / "claude")
        self.env = {name: "test-value" for name in check.REQUIRED}
        self.env["ANTHROPIC_API_KEY"] = "secret-test-key"

    def run_main(self, argv=(), env=None, settings=(), run=None):
        env = self.env if env is None else env
        output = io.StringIO()
        run_mock = patch.object(check.subprocess, "run",
                                side_effect=run or [VERSION])
        with patch.object(check, "find_claude", return_value=self.claude), \
                patch.dict(os.environ, env, clear=True), \
                patch.object(check, "settings_files", return_value=list(settings)), \
                run_mock as run_spy, \
                patch("sys.argv", ["check.py", *argv]), \
                contextlib.redirect_stdout(output):
            result = check.main()
        return result, output.getvalue(), run_spy

    def write_settings(self, name, env):
        path = Path(self.tmp.name) / name
        path.write_text(json.dumps({"env": env}), encoding="utf-8")
        return path

    def test_empty_higher_priority_required_setting_blocks_ready(self):
        env = dict(self.env)
        del env["ANTHROPIC_MODEL"]
        user = self.write_settings("user.json", {"ANTHROPIC_MODEL": "model-a"})
        project = self.write_settings("project.json", {"ANTHROPIC_MODEL": ""})
        code, output, _ = self.run_main(env=env, settings=[user, project])
        self.assertEqual(code, 2)
        self.assertIn("ANTHROPIC_MODEL 为空", output)
        self.assertNotIn("配置齐全", output)

    def test_non_string_required_setting_blocks_ready(self):
        project = self.write_settings("project.json", {"ANTHROPIC_MODEL": 123})
        code, output, _ = self.run_main(settings=[project])
        self.assertEqual(code, 2)
        self.assertIn("不是字符串", output)

    def test_smoke_rejects_unrelated_result_containing_ok(self):
        for result_text in ("booking", "not ok", "broken"):
            response = SimpleNamespace(
                stdout=json.dumps({"result": result_text, "is_error": False}),
                stderr="", returncode=0)
            with self.subTest(result=result_text):
                code, _, _ = self.run_main(argv=["--smoke"], run=[VERSION, response])
                self.assertEqual(code, 4)

    def test_smoke_accepts_ok_with_whitespace_and_punctuation(self):
        response = SimpleNamespace(
            stdout=json.dumps({"result": " OK. ", "is_error": False}),
            stderr="", returncode=0)
        code, output, _ = self.run_main(argv=["--smoke"], run=[VERSION, response])
        self.assertEqual(code, 0)
        self.assertIn("冒烟通过", output)

    def test_rejects_nonpositive_timeout(self):
        for argv in (["--smoke", "--timeout", "-1"], ["--timeout", "0"]):
            with self.subTest(argv=argv), \
                    patch("sys.argv", ["check.py", *argv]), \
                    patch.object(check.subprocess, "run") as run_spy, \
                    contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as ctx:
                    check.main()
            self.assertEqual(ctx.exception.code, 2)
            run_spy.assert_not_called()

    def test_optional_value_in_settings_counts_as_set(self):
        settings = self.write_settings(
            "user.json", {"CLAUDE_CODE_EFFORT_LEVEL": "high"})
        code, output, _ = self.run_main(settings=[settings])
        self.assertEqual(code, 0)
        self.assertIn("[ok] CLAUDE_CODE_EFFORT_LEVEL 已设置", output)


if __name__ == "__main__":
    unittest.main()
