#!/usr/bin/env python3
"""克劳德壳子配置检查：claude 在不在、四档齐不齐、残留覆盖、冒烟问答。

只读检查，不改任何配置。key 只报有无，绝不打印值。
退出码：0 就绪；2 配置缺项或冲突；3 没装 claude；4 冒烟失败。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REQUIRED = [
    "ANTHROPIC_BASE_URL",
    "ANTHROPIC_MODEL",
    "ANTHROPIC_DEFAULT_OPUS_MODEL",
    "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    "ANTHROPIC_DEFAULT_FABLE_MODEL",
    "CLAUDE_CODE_SUBAGENT_MODEL",
]
# 鉴权二选一：官方接入页用哪个就填哪个，两个都填可能冲突
AUTH_VARS = ["ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY"]
OPTIONAL = [
    "CLAUDE_CODE_AUTO_COMPACT_WINDOW",
    "CLAUDE_CODE_EFFORT_LEVEL",
    "ANTHROPIC_SMALL_FAST_MODEL",
    "API_TIMEOUT_MS",
    "CLAUDE_CODE_MAX_OUTPUT_TOKENS",
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC",
    "CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS",
    "CLAUDE_CONFIG_DIR",
]


def find_claude():
    p = shutil.which("claude")
    if p:
        return p
    cand = Path.home() / ".local" / "bin" / "claude"
    return str(cand) if cand.exists() else None


def settings_files():
    """用户级（CLAUDE_CONFIG_DIR 优先）+ 当前项目级 settings 文件。"""
    files = []
    cfg = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    base = Path(cfg).expanduser() if cfg else Path.home() / ".claude"
    files.append(base / "settings.json")
    files.append(base / "settings.local.json")
    proj = Path.cwd() / ".claude"
    files.append(proj / "settings.json")
    files.append(proj / "settings.local.json")
    seen, out = set(), []
    for f in files:
        if str(f) not in seen:
            seen.add(str(f))
            out.append(f)
    return out


def configured_values(name):
    """Return shell and settings values without exposing them in diagnostics."""
    values = []
    shell_value = os.environ.get(name, "").strip()
    if shell_value:
        values.append(("终端变量", shell_value))
    for settings in settings_files():
        if not settings.exists():
            continue
        try:
            env = json.loads(settings.read_text(encoding="utf-8")).get("env", {})
        except (OSError, UnicodeError, json.JSONDecodeError, AttributeError):
            continue
        if isinstance(env, dict):
            value = env.get(name)
            if isinstance(value, str) and value.strip():
                values.append((str(settings), value.strip()))
    return values


def main():
    ap = argparse.ArgumentParser(description="克劳德壳子配置检查")
    ap.add_argument("--smoke", action="store_true",
                    help="配置齐全时发一句无头问答验通（会消耗少量额度）")
    ap.add_argument("--timeout", type=int, default=120, help="冒烟超时秒数")
    ap.add_argument("--smoke-debug", action="store_true",
                    help="冒烟失败时打印最多 500 字符原始响应（可能含端点回显，默认不打印）")
    args = ap.parse_args()
    if args.timeout <= 0:
        ap.error("--timeout 必须为正数")

    claude = find_claude()
    if not claude:
        print("[缺] 没找到 claude 命令。装法：npm install -g @anthropic-ai/claude-code"
              "（需 Node.js 18+，新版建议 22+）")
        return 3
    try:
        ver = subprocess.run([claude, "--version"], capture_output=True,
                             text=True, timeout=30)
        if ver.returncode != 0:
            detail = (ver.stderr.strip() or ver.stdout.strip())[:200]
            print(f"[缺] claude --version 退出码非零（{ver.returncode}）"
                  + (f"：{detail}" if detail else ""))
            return 3
        print(f"[ok] claude: {claude}  版本: {ver.stdout.strip() or ver.stderr.strip()}")
    except Exception as e:
        print(f"[缺] claude --version 跑不起来：{e}")
        return 3

    problems = []
    auth_set = [v for v in AUTH_VARS if configured_values(v)]
    if not auth_set:
        problems.append("ANTHROPIC_AUTH_TOKEN/ANTHROPIC_API_KEY（二选一）")
        print("[缺] 鉴权变量未设置：ANTHROPIC_AUTH_TOKEN 与 ANTHROPIC_API_KEY "
              "按官方接入页二选一填")
    elif len(auth_set) == 2:
        problems.append("ANTHROPIC_AUTH_TOKEN 与 ANTHROPIC_API_KEY 同时存在")
        print("[冲突] ANTHROPIC_AUTH_TOKEN 与 ANTHROPIC_API_KEY 同时存在，"
              "可能冲突；按官方接入页只留一个。")
    else:
        print(f"[ok] {auth_set[0]} 已设置（值不打印）")

    for name in REQUIRED:
        values = configured_values(name)
        if not values:
            problems.append(name)
            print(f"[缺] {name} 未设置")
        else:
            print(f"[ok] {name} 已设置（值不打印）")
    for name in OPTIONAL:
        val = configured_values(name)
        print(f"[{'ok' if val else '提示'}] {name}"
              + (" 已设置（值不打印）" if val else " 未设置（可选，见 SKILL.md 第三步）"))

    # settings.json 的 env 会覆盖终端变量：与 shell 不一致即冲突，阻塞就绪判定
    for settings in settings_files():
        if not settings.exists():
            continue
        try:
            data = json.loads(settings.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("顶层必须是对象")
            env = data.get("env", {})
            if not isinstance(env, dict):
                raise ValueError("env 必须是对象")
        except Exception as e:
            problems.append(f"{settings} 解析失败")
            print(f"[冲突] {settings} 格式无效，Claude Code 可能读不了它。")
            continue
        for k, v in env.items():
            if not k.startswith(("ANTHROPIC_", "CLAUDE_CODE_", "API_TIMEOUT")):
                continue
            if k in REQUIRED or k in AUTH_VARS:
                if not isinstance(v, str) or not v.strip():
                    problems.append(f"{settings} 中 {k} 为空或不是字符串")
                    print(f"[冲突] {settings} 的 env 里 {k} 为空或不是字符串，"
                          "会覆盖其它来源的有效值；删掉该项或填有效值。")
                    continue
            shell_val = os.environ.get(k, "").strip()
            if shell_val and str(v).strip() != shell_val:
                problems.append(f"{settings} 中 {k} 与终端变量冲突")
                print(f"[冲突] {settings} 的 env 里 {k} 与终端导出值不一致，"
                      "settings 的值会覆盖终端；换模型家时先清残留再写新值。")
            elif not shell_val:
                print(f"[提示] {k} 只在 {settings} 的 env 里设置，"
                      "终端检查看不到它，实际以 settings 为准。")

    if problems:
        print(f"\n结论：未就绪，{len(problems)} 项问题：{'; '.join(problems)}。"
              "四档漏填会在后台/子智能体场景静默失败，补齐再开工。")
        return 2

    if args.smoke:
        print("\n冒烟：claude -p 一句问答（无工具、不存会话）…")
        cmd = [claude, "-p", "只回复 OK 两个字母",
               "--tools", "", "--no-session-persistence",
               "--output-format", "json"]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True,
                               timeout=args.timeout)
            ok, detail = False, (r.stdout or r.stderr or "").strip()
            reason = "回复不是 OK"
            try:
                data = json.loads(r.stdout)
                if not isinstance(data, dict):
                    raise ValueError("冒烟输出不是 JSON 对象")
                result = str(data.get("result", ""))
                ok = (r.returncode == 0 and data.get("is_error") is False
                      and result.strip().lower().rstrip(".!。") == "ok")
                if data.get("is_error") is not False:
                    reason = "is_error 不为 false"
                elif r.returncode != 0:
                    reason = "进程退出码非零"
                detail = result or detail
            except Exception:
                ok = False
                reason = "冒烟输出不是有效 JSON 对象"
            if ok:
                print(f"[ok] 冒烟通过，回复：{detail[:200]}")
            else:
                # 原始响应可能含端点回显的凭据/请求内容，默认不打印；
                # 需要排障时显式加 --smoke-debug。
                print(f"[失败] 退出码 {r.returncode}，{reason}。"
                      + (f"原始输出：{detail[:500]}" if args.smoke_debug
                         else "（原始响应未打印，加 --smoke-debug 查看）"))
                print("排查顺序：端点与 key 是否同站同套餐 → 四档全填 → "
                      "settings.json 残留 → 模型名拼写 → 额度。")
                return 4
        except subprocess.TimeoutExpired:
            print(f"[失败] 冒烟超时（{args.timeout}s），查网络与端点。")
            return 4
    else:
        print("\n结论：配置齐全。加 --smoke 可发一句问答验通端点与 key。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
