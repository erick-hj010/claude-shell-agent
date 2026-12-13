# claude-shell-agent: A Claude Code Shell Sub-Agent

[中文](README.md) · [日本語](README.ja.md)

Connect third-party or free models that support Tool Use and the Anthropic protocol to Claude Code as a sub-agent, then install skills for it. Your primary agent acts as the coordinator: selecting a model, configuring the endpoint, installing skills, setting task scope, dispatching work, and verifying saved output. You step in only to obtain an API key and make decisions.

After installation, tell your agent: “Use the claude-shell-agent skill to set up a sub-agent for grunt work. First check which free tiers can run inside the shell, then configure it and show me a verified smoke test.”

Install:

```bash
npx skills add erick-hj010/claude-shell-agent
```

## What It Is

A model called through a bare API has only a mouth: it cannot read files or run commands. The Claude Code shell gives it hands and eyes: reading and editing files, running commands, searching, sub-tasks, and a skills system. DeepSeek, Kimi, GLM, and MiniMax offer official Anthropic-compatible endpoints. A few environment variables connect them to the shell without a middleware layer.

This skill is written for agents and walks them through the setup:

1. Choose the sub-agent model (prefer official Anthropic-compatible endpoints; the endpoint table includes verification dates).
2. Install Claude Code (the official npm package).
3. Configure environment variables — **fill in all four model tiers**; missing entries can silently break background tasks.
4. Install skills for the sub-agent (`.claude/skills/`, directly portable from Muse skills because they share the same structure).
5. Explain saved deliverables and self-reported verification counts in the project `CLAUDE.md`.
6. Run two smoke tests: a one-line question and a small skill-enabled task; accept only saved artifacts.
7. Follow dispatch rules: scope, acceptance, and cost awareness (for small tasks, a bare API call is more economical; do not wrap it in the shell).

A configuration checker is included. It reports whether configuration is present without printing keys:

```bash
python3 scripts/check.py           # 只查配置
python3 scripts/check.py --smoke   # one Q&A to verify (raw response hidden on failure; --smoke-debug to show)
```

A typical coordinator dispatch (permissions and budget are constrained; the response is JSON):

```bash
CLAUDE_CONFIG_DIR=<小弟专属配置目录> claude -p "<派单全文>" \
  --permission-mode acceptEdits \
  --allowedTools "Read,Write,Edit,Bash(python3 *)" \
  --max-budget-usd <本单预算上限> \
  --output-format json
```

Keep the sub-agent's configuration in a separate directory rather than your existing `~/.claude`. Switching providers or clearing residue will not affect your original configuration.

## How It Relates to Other Optional-Pack Skills

- **AI Free-Tier Radar** (`free-ai-radar`): finds current free or low-cost quotas. Most entries use the OpenAI format; only those with an Anthropic-compatible endpoint can run directly in the shell. Check the protocol for each candidate. When a quota expires, return to the radar and switch providers; replace the configuration, not the workflow.
- **Residential-network skill + headed browser** (`vpngate-auto-sub`, `agent-headed-browser`): provide an exit route and browser when the sub-agent needs to operate websites.
- **Temporary email for agents** (`agent-temp-mail`): a test inbox for registration and login flows.

In one line: the radar finds free quotas (filter for Anthropic compatibility) → this skill installs a model in the shell and adds skills → the coordinator scopes and dispatches work, the sub-agent saves results, and the coordinator verifies them → when a quota expires, switch providers without changing the workflow.

## Boundaries

- Read keys only from environment variables or system secure storage; never put them in the repository or documentation.
- The shell has fixed overhead and is worthwhile for longer grunt-work tasks; a bare API call is faster for a simple question and answer.
- The sub-agent is a stateless worker. Judgment and final review stay with the coordinator.

MIT License.
