# claude-shell-agent：克劳德壳子小弟

[English](README.en.md) · [日本語](README.ja.md)

把支持 Tool Use 且兼容 Anthropic 协议的第三方/免费模型
接进 Claude Code 壳子当小弟，再把技能装进去。
你的主智能体当总管：选模型、配端点、装技能、定标派活、验收落盘，
你只在拿 key 和拍板时出现。

装好后对她说一句：「用克劳德壳子技能，给我配一个小弟干苦力活，
先查免费额度里能进壳子的，配好冒烟验给我看。」

安装：

```bash
npx skills add erick-hj010/claude-shell-agent
```

## 这是什么

裸调 API 的模型只有一张嘴，读不了文件、跑不了命令。
Claude Code 壳子给它手和眼睛：读文件、改文件、跑命令、搜索、
子任务、技能系统。DeepSeek、Kimi、GLM、MiniMax 都有官方
Anthropic 兼容端点，改几个环境变量就能把模型接进壳子，
不用中间层。

这个技能写给智能体看，教它一步步落地：

1. 选小弟模型（优先官方 Anthropic 兼容端点，端点表带核实日期）
2. 装 Claude Code（官方 npm 包）
3. 配环境变量——**四档模型映射全填**，漏填后台任务静默失败
4. 给小弟装技能（`.claude/skills/`，与 Muse 技能同构可直接搬）
5. 项目 `CLAUDE.md` 写清交付落盘与自报校验数
6. 两级冒烟：一句问答＋带技能的小任务，只认落盘产物
7. 派活规矩：定标、验收、成本意识（小活裸调更划算，不套壳子）

附检查脚本，配置齐不齐一跑便知，key 只报有无不打印（冒烟失败默认不打印原始响应，排障加 `--smoke-debug`）：

```bash
python3 scripts/check.py           # 只查配置
python3 scripts/check.py --smoke   # 再发一句问答验通
```

总管实际派单长这样（权限、预算都收着，回报是 JSON）：

```bash
CLAUDE_CONFIG_DIR=<小弟专属配置目录> claude -p "<派单全文>" \
  --permission-mode acceptEdits \
  --allowedTools "Read,Write,Edit,Bash(python3 *)" \
  --max-budget-usd <本单预算上限> \
  --output-format json
```

小弟的配置单开目录，不写进你原有的 `~/.claude`，
换模型家、清残留都不伤原配置。

## 与可选包其他技能的关系

- **AI 免费额度搜查**（free-ai-radar）：找当前免费/低价额度，
  雷达条目多数是 OpenAI 格式，能直接进壳子的只有
  带 Anthropic 兼容端点的那部分，筛选时逐条确认协议；
  额度到期回雷达换下一家，配置整套换、流程不换。
- **家宽技能＋有头浏览器**（vpngate-auto-sub、agent-headed-browser）：
  小弟要上网操作站点时的出口与浏览器。
- **智能体临时邮箱**（agent-temp-mail）：测注册登录流程的测试收件箱。

工作流一句话：雷达搜集免费额度（先筛 Anthropic 兼容的）→
本技能把模型装进壳子配技能 → 总管定标派活、小弟执行落盘、总管验收 →
额度到期换下一家，流程不换、配置整套换。

## 边界

- key 只从环境变量或系统安全存储读，不进仓库、不进文档。
- 壳子有固定开销，长程苦力活才划算；一问一答裸调更快。
- 小弟是无状态干活者，判断与终审归总管，不外包。

MIT 许可。
