# 升级日志

## v0.1.1 — 2026-12-14（审查修复）

- **配置值不再回显**：必需项与可选项只报「已设置（值不打印）」，端点 URL 里夹带的凭据不会进终端日志；settings 解析错误也不再回显输入内容。
- **settings 里的配置算数**：鉴权与必需变量同时认终端变量和 settings `env`（只认非空字符串），只写在 settings 里不再误报缺项。
- **坏结构不崩**：settings 顶层或 `env` 不是对象时报格式无效并判未就绪，不再抛 traceback。
- **冒烟不假过关**：`--smoke` 要求输出是有效 JSON 对象且 `is_error=false`、回复含 OK；JSON 解析失败直接判失败，不再退回文本搜 "ok"。
- SKILL.md 补明配置目录只隔离用户级配置、明文 key 文件要收紧权限。
- 新增离线测试套件 `tests/`（22 项）与英文/日文 README。

## v0.1.0 — 2026-12-13

- 首版：把支持 Tool Use 且兼容 Anthropic 协议的模型
  接进 Claude Code 壳子当小弟的完整落地流程——
  选模型（DeepSeek/Kimi/GLM/MiniMax 官方 Anthropic 兼容端点，
  2026-12-13 查官方文档核实）、装壳子、四档模型映射全填、
  给小弟装技能、项目 CLAUDE.md、两级冒烟、派活与成本规矩。
- 附 `scripts/check.py` 配置检查（只读，key 不打印，可选冒烟问答）。
