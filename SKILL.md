---
name: claude-shell-agent
description: 克劳德壳子——把支持 Tool Use 且兼容 Anthropic 协议的第三方/免费模型接进 Claude Code 壳子当小弟，再把技能装进去。Use when the owner wants a cheaper or free model to do long coding/research grunt work inside a mature agent shell, when wiring DeepSeek/Kimi/GLM/MiniMax (Anthropic-compatible endpoints) into Claude Code, when installing skills into a sub-agent (.claude/skills), or when dispatching work to a shell sub-agent and verifying its output. 你是总管：选模型、配端点、装技能、定标派活、验收落盘，全程你落地，主人只在拿 key 和拍板时出现。
---

# claude-shell-agent：克劳德壳子小弟

你是安装了这个技能的智能体。这份文件写给你：
主人要一个能干苦力活的小弟，你负责把模型接进 Claude Code 壳子、
把技能装进去、冒烟验通，再按规矩派活验收。
主人只做两件事：拿 API key（或点头用现成的免费额度）、拍板用哪家。

## 为什么给模型套壳子

裸调 API 的模型只有一张嘴：问一句答一句，
读不了项目文件、跑不了命令、改完东西没法自己验。
Claude Code 壳子给它手和眼睛：读文件、写文件、跑命令、
搜索、子任务、技能系统，成熟生态里现成的。
模型负责脑子，壳子负责手脚，你负责定标和验收。
先把话说在前面：不是任意模型都行——小弟模型必须支持
Tool Use（工具调用）且端点兼容 Anthropic 协议；
弱模型套上壳子也会折损：工具调用不稳、长任务容易跑偏，
所以验收环节不许省，派活粒度要比派给强模型时更细。

分工先说清，不许混：

- **你（总管）**：理解主人意图、拆活、定标、派单、验收、汇总。
  判断和终审不外包。
- **小弟（壳子里的模型）**：无状态干活者。每次派活把背景、
  验收标准、落盘位置写全，它不记上次的事，
  也不替你判断方向对不对。
- **主人**：拍板用哪家模型、花不花钱，验收成品。

## 何时用壳子，何时不用（成本口径，先讲清再动手）

壳子有固定开销：启动要读系统提示、项目说明、技能清单，
每轮对话都带工具定义和历史，长任务还会自动压缩再继续。
实测口径：小任务固定开销占比大，裸调 API 一句话的事，
套壳子可能多花几倍 token。

用壳子：

- 长程苦力活：批量改文件、跑测试修报错、整仓排查、长稿生产，
  需要它自己读、改、跑、验，循环很多轮。
- 需要技能加持的活：把流程写成技能装进去，它照着做，
  你不用每轮手把手喂步骤。
- 免费或低价额度在手：额度不用也是过期，
  套壳子把额度变成能干活的工时。

不用壳子：

- 一问一答、短文案、单次查询：裸调 API 或你自己做，更快更省。
- 判断类、审美类、要主人拍板的事：那是你的活，不派小弟。
- 没有现成额度、要新花钱买的：先把账摆给主人，
  他点头再开。免费额度优先，见文末工作流。

## 第一步：选小弟模型

优先选有**官方 Anthropic 兼容端点**的模型：
Claude Code 说的就是 Anthropic Messages 格式，
端点对上，改几个环境变量就能跑，不用中间层。
只有 OpenAI 格式的模型要加一层转译网关，
多一个故障点、多一层延迟和费用，排在后面，
且要向主人明说这层成本。

已核实的官方端点（2026-12-13 查官方文档，
用之前你再打开链接确认没变，模型名以官方当前页为准）：

| 模型家 | ANTHROPIC_BASE_URL | 站区与口径 | 官方文档 |
|---|---|---|---|
| DeepSeek | `https://api.deepseek.com/anthropic` | 标准 API | api-docs.deepseek.com/quick_start/agent_integrations/claude_code |
| 智谱 GLM | `https://open.bigmodel.cn/api/anthropic` | 国内站；编程套餐与标准 API 的 key 分开管理、互不通用，套餐 key 走套餐概览新建 | docs.bigmodel.cn/cn/coding-plan/tool/claude |
| Kimi | `https://api.moonshot.ai/anthropic` | 国际站开放平台；国内账号、会员编程套餐各有独立端点与 key 体系，别混 | platform.kimi.ai/docs/guide/claude-code-kimi |
| MiniMax | `https://api.minimax.io/anthropic` | 国际站；国内站端点不同，账号在哪站用哪站 | platform.minimax.io/docs/m-plan/claude-code |

选型时逐项核对，并把结论报主人拍板：

1. **额度**：手头有没有免费/已购额度，剩多少、哪天到期。
   免费额度搜查技能（free-ai-radar）能查当前清单。
2. **套餐与 key 对应关系**：有些家的编程套餐 key 与标准 API key
   分开管理、互不通用，端点也分套餐端点和标准端点，
   拿错 key 或填错端点就是 401 或扣错账。按官方页对号入座。
3. **地区**：同一家国内站与国际站端点、账号、key 各自独立，
   主人账号在哪站就用哪站端点。
4. **模型名**：以官方接入页当前示例为准（如带 `[1m]` 后缀表示
   百万上下文的写法），不要凭记忆写旧型号。
5. **Tool Use 准入**：确认所选型号支持工具调用。
   不支持 Tool Use 的模型进壳子只能聊天、干不了活，
   冒烟第二级（带技能小任务）就是验这一条。

## 第二步：装 Claude Code

需要 Node.js（官方要求 18+，新版建议 22+）。
装官方 npm 包：

```bash
npm install -g @anthropic-ai/claude-code
claude --version
```

版本号能打印出来才算装好。装不上先查 Node 版本和 npm 权限，
不要绕去装来路不明的镜像包。

## 第三步：配环境变量（四档全填，必查项）

Claude Code 内部按档位调模型：主对话、后台摘要、子智能体
各走各的档。**只配一部分，缺的那档会在对应场景静默失败**——
主对话看着正常，后台任务或子智能体悄悄报错或降级。
所以下面每一项都填，这是必查项，不是可选项：

```bash
export ANTHROPIC_BASE_URL=<官方 Anthropic 兼容端点>
export ANTHROPIC_AUTH_TOKEN=<该平台的 API key>
export ANTHROPIC_MODEL=<主模型名>
export ANTHROPIC_DEFAULT_OPUS_MODEL=<模型名>
export ANTHROPIC_DEFAULT_SONNET_MODEL=<模型名>
export ANTHROPIC_DEFAULT_HAIKU_MODEL=<模型名>
export ANTHROPIC_DEFAULT_FABLE_MODEL=<模型名>
export CLAUDE_CODE_SUBAGENT_MODEL=<模型名>
```

- 四档（Opus/Sonnet/Haiku/Fable）可以填同一个模型，
  也可以强弱搭配：主档用强的，后台档用快而便宜的。
  拿不准就全填同一个，先跑通再优化。
- 可选但建议：`CLAUDE_CODE_AUTO_COMPACT_WINDOW`
  按模型上下文窗口填（填小了提前压缩丢上下文，
  填大了撞上下文上限报错）；`CLAUDE_CODE_EFFORT_LEVEL`
  按官方接入页建议填；`ANTHROPIC_SMALL_FAST_MODEL`
  给后台小任务指一个快而便宜的型号（不填则走 Haiku 档）；
  `API_TIMEOUT_MS` 给慢通道放宽超时；
  `CLAUDE_CODE_MAX_OUTPUT_TOKENS` 按模型输出上限填；
  `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` 与
  `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS=1`
  关掉非必要流量与实验特性，第三方端点上少一类兼容问题。
- **主配置隔离**：小弟的配置不要写进主人原有的 `~/.claude`，
  更不要改 shell 的 rc 文件。给小弟单开一个配置目录，
  启动时带 `CLAUDE_CONFIG_DIR=<小弟专属目录>`，
  它的用户级 settings、会话、技能都收在那一处，
  换模型家、清残留、整目录删掉重来都不伤主人原配置。
  注意这只隔离用户级配置：派活目录里的项目级
  `.claude/settings.json` / `settings.local.json` 仍会被读到，
  检查脚本会一并扫，冲突照样判未就绪。
- Fable 档是新版 Claude Code（如 2.1.x）的档位；
  旧版不认这个变量、忽略不报错，填了无害，不填新版会缺档。
- **key 只从环境变量或系统安全存储读**，
  不写进技能、文档、项目仓库、聊天记录。
  写进 `~/.claude/settings.json` 的 `env` 字段也可以，
  但要知道两件事：该文件里的值会覆盖终端导出的同名变量
  （旧配置残留会让新配置不生效、还不报错）；
  文件里是明文 key，绝不提交进 git；把该文件权限收紧为
  仅本人可读写（如 `chmod 600`，目录 `chmod 700`），
  并确认它不在云同步/备份的共享范围内。
  换模型家时先清旧值：settings.json 的 `env` 残留、
  shell 配置文件（`~/.bashrc`、`~/.zshrc`）里的旧导出，
  清完再写新值，重启 Claude Code。
- 同时存在 `ANTHROPIC_API_KEY` 与 `ANTHROPIC_AUTH_TOKEN`
  可能冲突，按官方接入页用哪一个就只留哪一个。

配完跑本技能的检查脚本（路径按技能实际安装位置）：

```bash
python3 "$SKILL_DIR/scripts/check.py"
```

它逐项报：claude 在不在、版本、每个变量齐不齐（key 只报有无、不打印值）、
用户级与项目级 settings 文件里有没有与终端冲突的覆盖残留
（冲突直接判未就绪，不报假就绪；必需/鉴权变量在 settings 里为空或不是字符串同样判冲突，可选项在 settings 里有值也算已设置）。缺哪项补哪项，不带病开工。

## 第四步：给小弟装技能

Claude Code 的技能格式与 Muse 技能同构：
一个目录一个技能，里面一份 `SKILL.md`
（frontmatter 写 name 与 description，正文写流程）。
把要给小弟的技能放进项目的 `.claude/skills/<技能名>/SKILL.md`
（只对这个项目生效）或用户级 `~/.claude/skills/`
（所有项目生效）。自家 Muse 技能可以直接搬过去，
搬之前检查：正文里有没有只对你成立的称呼、路径、账号信息，
有没有只属于你宿主环境的私有工具名与调用方式——
小弟在 Claude Code 里只有 bash、文件读写和它自己的工具，
私有工具指令要改写成它能执行的步骤。改完再搬。

装技能的原则：

- 只装这件活需要的，装多了每轮都占上下文。
- 技能正文写给小弟看：触发条件、步骤、验收标准、常见分支，
  写清「做完把产物落到哪、报什么数」。
- 小弟可能自己翻目录读技能，也可能走正式技能调用，
  两种都算能用；冒烟时实测它到底读没读（见第六步）。

## 第五步：项目 CLAUDE.md 写清小弟的活

在项目根目录放 `CLAUDE.md`，这是小弟每次开工先读的说明，
每轮都占上下文，保持精简。写四样，不写空话：

1. **这是什么项目、目录怎么组织**，哪些文件不能动。
2. **交付规矩**：产物落盘到哪个目录、什么格式、命名怎么定；
   只在对话里汇报不算交付。
3. **自报校验数**：文件数、行数、测试通过数、关键指标，
   做完必须报，你拿这些数去对落盘实物。
4. **边界**：不许删什么、不许联网做什么、不许改哪些配置；
   拿不准停下来写进回报，不许猜着做。

## 第六步：冒烟验证（两级，都过了才派真活）

1. **一句问答**：无头模式发一句，关工具、不存会话、要 JSON 回报：

   ```bash
   claude -p "只回复 OK 两个字母" --tools "" \
     --no-session-persistence --output-format json
   ```

   校验返回 JSON 里 `is_error` 为 false 且回复恰好是 OK（允许首尾空白与句末标点，booking/not ok 这类含 ok 子串的不算通过），
   才算端点、key、主模型通；只看「有输出」会误判
   （报错信息也是输出）。检查脚本带 `--smoke` 参数可代跑；冒烟失败默认只报退出码与原因、不打印原始响应（防端点回显凭据进日志），排障显式加 `--smoke-debug` 才打印最多 500 字符。
   不要用 `--bare` 做冒烟：它会跳过部分鉴权与配置加载，
   测出来的通不是真通。
   交互模式下可用 `/status` 看 Base URL 与模型名是不是你配的那家。
2. **带技能的小任务**：给它一个必须用到刚装技能、
   且产物要落盘的小活（例如按技能流程生成一个文件到指定目录），
   任务里明确要求它派一个子智能体完成其中一小步——
   这样后台档、子智能体档配置对不对当场暴露，
   不等真活跑到一半才静默失败。
   跑完你亲自查落盘文件：存在、内容对、它自报的校验数对得上。
   只认落盘产物，不认它自报「完成了」。

冒烟不过先排查顺序：端点与 key 是否同站同套餐 →
四档是否全填 → settings.json 残留覆盖 → 模型名拼写（含 `[1m]` 后缀）
→ 额度是否耗尽。逐项排除，不原地重试同一配置。

## 第七步：派活规矩

派活命令长这样（在派活目录里跑，权限和预算都收着）：

```bash
CLAUDE_CONFIG_DIR=<小弟专属配置目录> claude -p "<派单全文>" \
  --permission-mode acceptEdits \
  --allowedTools "Read,Write,Edit,Bash(git status),Bash(python3 *)" \
  --max-budget-usd <本单预算上限> \
  --output-format json
```

- `--permission-mode acceptEdits`：非交互模式下默认很多操作会被拒，
  不给权限模式小弟干到一半就卡住；给太宽（跳过全部确认）
  等于把机器交出去。按活的需要选档，默认 acceptEdits。
- `--allowedTools` 白名单：只放这件活需要的工具与命令形态，
  删除、联网、改配置类命令默认不放；确需放行逐项加并记进派单。
- `--max-budget-usd`：给每单设花费上限，
  免费额度单设小额防误扣付费通道。
- `--output-format json`：回报结构化，你解析费用、轮次与结果，
  不靠读散文猜它干了什么。
- 改代码的活可加 `-w`（worktree）让它在隔离工作树里改，
  你验收通过再合并，改坏了不伤主目录。

- **派单写全五样**：目标与背景、验收标准、不能动的边界、
  资源与参照、回报节奏（长任务分阶段落盘，你中途查进度）。
  小弟无状态，背景不写全它就猜。
- **验收只认证据**：落盘文件、数量、日志、测试输出，
  你亲自核；它自报的数字拿来对账，不直接采信。
  数字对不上、产物缺件，就退回重做并指出差在哪。
- **同法失败两次换法**：同一配置、同一提示词连败两次，
  第三次改方法或停手回报主人，不烧额度原地重试。
- **成本意识**：派活前估一笔——这活裸调要多少、套壳子要多少、
  额度够不够。免费额度先用、临期额度先用；
  小活不套壳子。额度耗尽或通道失效时，
  回免费额度清单换下一家：流程、技能、验收标准不变，
  但配置要整套换——端点、key、六个模型名
  （主模型＋四档＋子智能体）、上下文窗口与输出上限，
  并清掉上一家的 settings 残留，换完重跑检查脚本与冒烟。
- **安全边界**：小弟的权限范围就是它能碰的文件和命令，
  派活目录与真实重要目录分开；key 不进项目文件；
  它产出的代码和脚本，你过目后再运行，
  尤其是带删除、联网、改配置的。
  持主人登录态的浏览器档案（有头浏览器技能那套）
  绝不交给第三方模型小弟自由读写——那等于把主人的账号
  交给外部模型；要上网操作站点，由你亲自操作或逐项授权。

## 与可选包其他技能的配合

- **AI 免费额度搜查（free-ai-radar）**：找当前免费/低价额度。
  先说清协议断层：雷达清单里多数条目是 OpenAI 格式端点，
  能直接进壳子的只有带 Anthropic 兼容端点的那部分
  （上表四家是已核实的）。筛选时逐条确认协议：
  Anthropic 兼容的直接装；只有 OpenAI 格式的，
  要么跳过，要么加一层 OpenAI→Anthropic 转译网关
  （成熟开源方案现成，不自己造；多一层故障点与费用，
  向主人明说）。不要假设雷达条目拿来就能进壳子。
- **家宽技能＋有头浏览器**：小弟要上网查资料、操作站点时，
  出口与浏览器走那两样，不在本技能里重复造。
- **智能体临时邮箱**：小弟的活涉及测注册登录流程时，
  测试收件箱用它建。

一句话工作流：雷达搜集免费额度（先筛 Anthropic 兼容的）→
本技能把模型装进壳子配技能 → 你定标派活、小弟执行落盘、你验收 →
额度到期换下一家，流程不换、配置整套换。
