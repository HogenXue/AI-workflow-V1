# AI-workflow-V1

本包提供 21 个可安装的 AI 协作 Skill、Trellis 兼容的全局 AGENTS 模板，以及共享默认配置（`config/`）。

GitHub：[HogenXue/AI-workflow-V1](https://github.com/HogenXue/AI-workflow-V1)

## 包含内容

| 组件            | 说明                                                                         |
| ------------- | -------------------------------------------------------------------------- |
| **Skills**    | AIHero 主流程与配套技能，以及 Memory、GitNexus 和用于文字润色的 Humanizer。安装清单见 `manifest.yaml` |
| **AGENTS 模板** | [AGENTS.global.md](agents/AGENTS.global.md)：跨项目通用规则；[AGENTS.project.md](agents/AGENTS.project.md)：项目补充规则；[AGENTS-egm.md](agents/AGENTS-egm.md)：EGM 项目补充规则 |
| **config/**   | 默认配置和有效配置运行时；项目可用 `hogen-codex.yaml` 覆盖                         |

Trellis 是任务、工件、状态和最终质量门的唯一所有者。本包安装经过 Trellis 适配的 AIHero 独立技能；同一需求不重复访谈、建规格或审查。记忆由 `memory` 对接 Recallium/Mem0，代码分析按需使用 GitNexus/Graphify。Graphify 通过独立组件安装。

| 阶段/目的 | 可安装入口 | 产物与边界 |
| --- | --- | --- |
| 文档化需求探索 | `grill-with-docs`、`grilling`、`domain-modeling` | 当前 PRD/Design 与既有领域/决定 Spec |
| 综合已确认规格 | `to-spec` | 当前 PRD；不再发一份外部规格 |
| 拆分交付与梳理决定 | `to-tickets`、`wayfinder` | 原生父子任务及当前 Design/Plan 的阻塞/决定地图 |
| 获取证据 | `research`、`prototype` | 当前 Task 的研究或原型，实施仍需对应授权 |
| 实施与审查 | `implement`、`tdd`、`code-review` | 原生执行阶段；Spec/Standards 融入一次 `trellis-check` |
| 完成后复盘 | `retro` | 一次证据复盘；复用当前 Task/Spec，修复、归档和 Git 仍需相应授权 |
| 可选第三方配置适配 | `setup-matt-pocock-skills`（显式调用） | 仅在确有第三方消费者时配置项目桥接；已适配 Skills 无需重复 setup |
| 会话交接 | `handoff` | 既有 Task/Journal 与工件指针 |
| 既有专项能力 | `grill-me`、`diagnosing-bugs`、`codebase-design`、`resolving-merge-conflicts` | 无状态 Grill 仍显式调用，其他能力服务当前任务 |

所有完整宿主安装和 `skills` 组件从同一 manifest 分发。完整安装还更新全局规则；单独安装 `skills` 不更新规则，需另行安装 `agents` 或宿主规则。AIHero 工程技能内置 Trellis 适配，无需将本仓库 `.trellis/` 或 `.claude/` 复制到其他项目；项目原生文件仍由项目管理。固定上游来源见 [归属说明](THIRD_PARTY_NOTICES.md) 和 `skills/aihero-provenance.json`。

`agents/` 内的文件是分发模板，不按这些文件名自动加载。Codex 实际指导按全局 home 到项目目录分层，近目录指导覆盖较早指导，同目录 override 优先且不会与普通 AGENTS 同时加载。更新模板后需明确安装并启动新会话核对有效来源；已有 override 可能仍是所选来源，安装器不会擅自删除它。项目模板只增补本地差异，放在 Trellis 管理区之外。[OpenAI 官方加载说明](https://learn.chatgpt.com/docs/agent-configuration/agents-md)

## 前置条件

- macOS / Linux：Bash
- Windows：PowerShell 7+（`pwsh`）；可用 `winget install Microsoft.PowerShell` 安装
- `python3 >= 3.10` 与 PyYAML；Python 3.10 另需 tomli（以下 requirements 已包含条件依赖）
- 缺失 GitNexus/Trellis 时需要 Node.js/npm；使用受支持的 Node.js LTS。npm 安装启用
  `--engine-strict`，版本不满足软件包要求时停止。Graphify 的独立环境需要 Python 的 `venv`/pip。

```bash
python3 -m pip install -r requirements-dev.txt
```

## 获取源码

```bash
git clone https://github.com/HogenXue/AI-workflow-V1.git
cd AI-workflow-V1
```

## 安装

### macOS / Linux（bash）

安装统一入口：`scripts/install.sh <deps|skills|audit-skills|graphify|agents|config|codex-merge|cursor-merge|claude-merge|minimax-merge|workbuddy-merge|antigravity-merge>`。TTY 下无参数运行进入交互向导（多选编号：`1` Codex、`2` Cursor、`3` Claude、`4` MiniMax Code、`5` WorkBuddy、`6` Antigravity，如 `1 3` / `4 5 6`）；非 TTY 无参数则打印用法并以 exit 2 退出。交互向导会按宿主逐项检测已有的 URL 型 MCP：显示当前 URL，并默认沿用；只有用户明确选择替换时才写入显式提供的 `--recallium-url` / `--mem0-url` 或交互输入的地址。Codex hooks 与 MCP 安装到用户级 `~/.codex`；Claude MCP 通过共享 JSON 驱动合并到用户级 `~/.claude.json`，全局规则写入 `~/.claude/CLAUDE.md`；两者都不需要项目路径。Cursor 的项目级 hooks/rules **必须显式选择** `--project-root`（或在交互菜单中选择，且仅当选中 Cursor）；**不会**静默使用当前 Git 根。每个组件独立预览、写入和备份；`agents --apply` 对 `AGENTS.md` / `CLAUDE.md` / `CODEBUDDY.md` 使用 `<!-- AI-WORKFLOW:START -->` / `<!-- AI-WORKFLOW:END -->` 管理块局部更新，保留块外用户自定义规则、保留 `config.toml` 与显式禁用 hooks 的设置及已有 override；内容无变更时不生成多余 `.bak`。Codex 的新/变化 hook 需要在原生 `/hooks` 中审核信任；安装文件不等于宿主已启用。`--no-hooks-feature` 保留为兼容参数。安装脚本支持通过 `AI_WORKFLOW_PYTHON` 指定解释器，并在系统 `python3` 缺少 PyYAML 时自动回退到仓库 `.venv`。

所有组件在覆盖、删除或迁移现有目标前都会先备份。备份直接写入所选备份目录，命名为 `<原名称>.<UTC 时间戳>.bak`；同一秒内重复执行会追加序号，绝不会覆盖已有备份。目录同样使用 `.bak` 后缀并保留完整内容。备份失败时当前组件立即停止，原目标保持不变。自定义 `--backup-dir` 不能等于正被备份的目标或位于其内部。

默认备份根统一为宿主目录下的 `.ai-workflow-backups`：Skill/config 使用其配对根（如 `~/.agents/.ai-workflow-backups`、`~/.cursor/.ai-workflow-backups`、`~/.claude/.ai-workflow-backups`），Codex AGENTS/MCP 使用 `~/.codex/.ai-workflow-backups`，Claude MCP（`~/.claude.json`）默认也写入 `~/.claude/.ai-workflow-backups`。旧版 `.codex-ultimate-v3-backups` 和 `.trellis-template-backups` 不会自动删除或迁移。

完整安装按组件顺序执行：每个组件保证“先备份、失败时局部回滚”，但不是跨组件的全局事务；后续组件失败时，已成功的前序组件不会自动撤销。不要并发运行多个安装器。历史 `.bak` 由使用者按需归档或删除，安装器不会自动清理。

| 组件           | 写入范围                         | 默认行为            |
| ------------ | ---------------------------- | --------------- |
| `audit-skills` | 只读审计所选宿主实际发现范围中的包管理 Skill | 同名异内容冲突返回非零；`--json` 输出报告 |
| `skills`     | manifest 中的 Skill 目录         | dry-run         |
| `graphify`   | `~/.agents/skills/graphify`（第三方 Graphify Skill） | dry-run；需已安装 Graphify CLI |
| `agents`     | `<agents-home>/<document>`（默认 `AGENTS.md`；Claude 用 `CLAUDE.md` + `--no-hooks-feature`） | dry-run；已有文件先备份 |
| `config`     | 指定的配置目录                      | dry-run         |
| `codex-merge` | Codex 全局 MCP + 用户级 `hooks.json` / `hooks/` | 写入 `${CODEX_HOME:-~/.codex}` |
| `cursor-merge` | Cursor MCP + 可选项目 `.cursor` hooks；rules `.mdc` 由 `agents/AGENTS.global.md` 动态生成 | 需显式 project-root 才写项目级 |
| `claude-merge` | Claude 用户级 MCP（`~/.claude.json` 的 `mcpServers`） | 不写项目 `.claude/` / `.mcp.json` |
| `minimax-merge` | MiniMax Code 用户级 MCP（默认 `~/.minimax/mcp.json`） | JSON；保留已有 `mcp/mcp.json` |
| `workbuddy-merge` | WorkBuddy / CodeBuddy 用户级 MCP（默认 `~/.codebuddy/.mcp.json`） | 按现有文件优先级合并；保留其它配置 |
| `antigravity-merge` | Antigravity 用户级 MCP（默认 `~/.gemini/config/mcp_config.json`） | 合并 JSON `mcpServers`，远程连接使用 `serverUrl` |

`skills` 与 `config` 默认 **copy**（独立副本，不依赖源码目录）；本地开发可用 **link** 实时同步。

### Windows（PowerShell 7+）

Windows 使用与 bash **行为对等** 的 PowerShell 实现（仅 `pwsh` 7+，不支持 Windows PowerShell 5.1）。入口：

- `scripts\install.cmd` — cmd 启动器，转发到 `pwsh -File scripts\install.ps1`
- `pwsh -File scripts\install.ps1` — 直接调用

组件名、标志与诊断前缀（`ERROR:` / `SKIP:` / `BACKUP:` / `INSTALLED:` / `CONFLICT:` 等）与 bash 对齐。Cursor 项目级 hooks/rules 同样必须显式 `--project-root`（或交互菜单选择），不会静默使用 Git 根。`--link` 失败时回滚并非零退出（不静默降级为 copy）；若无符号链接权限，请开启 [Developer Mode](https://learn.microsoft.com/windows/apps/get-started/enable-your-device-for-development) 或具备 `SeCreateSymbolicLinkPrivilege`。

```powershell
winget install Microsoft.PowerShell
```

```bat
scripts\install.cmd skills --dry-run --target %USERPROFILE%\.agents\skills
scripts\install.cmd skills --copy --replace --target %USERPROFILE%\.agents\skills
scripts\install.cmd cursor-merge --mcp-overwrite --project-root C:\path\to\repo
scripts\install.cmd claude-merge --mcp-overwrite --mem0-url https://example.test/mem0
```

```powershell
pwsh -File scripts\install.ps1 skills --dry-run --target "$env:USERPROFILE\.agents\skills"
pwsh -File scripts\install.ps1 skills --copy --replace --target "$env:USERPROFILE\.agents\skills"
pwsh -File scripts\install.ps1 claude-merge --mcp-overwrite --mem0-url https://example.test/mem0
pwsh -File scripts\install.ps1 --help
```

TTY 下无参数进入交互向导；非 TTY 无参数打印用法并以 exit 2 退出（与 bash 一致）。

### 预览（不写文件）

完整安装向导会在写入宿主配置前自动检测 GitNexus、Graphify、Trellis CLI。已有可用版本会保留；
缺失的 GitNexus/Trellis 通过 npm 全局安装，Graphify 使用 `~/.agents/tools/graphify` 中的独立 Python
环境。安装失败立即停止，完成安装后验证 CLI，当前安装进程自动补充 PATH。
脚本不修改终端启动文件；独立 `deps --apply` 会打印工具路径，必要时将它们加入终端 PATH。
Node.js/npm、Python/venv 本身缺失时会提示先安装，不会自动提权或安装系统运行时。
安装 CLI 不会执行 `trellis init`、GitNexus/Graphify 建图，也不会更改已有项目初始化状态。

只补装依赖：

```bash
bash scripts/install.sh deps --dry-run
bash scripts/install.sh deps --apply
```

Windows 对等命令：

```powershell
scripts\install.cmd deps --dry-run
scripts\install.cmd deps --apply
```

`--dry-run` 是默认模式，不联网安装、不创建工具环境。`--apply` 才执行安装。

```bash
bash scripts/install.sh skills --dry-run --target ~/.agents/skills
```

### Codex App（推荐目录）

```bash
bash scripts/install.sh skills --copy --replace --target ~/.agents/skills
```

### 全局 Graphify Skill

Graphify CLI 已安装时，可将其 Skill 安装到共享的 `~/.agents/skills/graphify`；不会写入任何项目目录：

```bash
bash scripts/install.sh graphify --dry-run
bash scripts/install.sh graphify --apply
```

Codex 的“Recommended full install”同样会执行该全局安装。若目标已存在，需显式传入
`--replace`，安装器会先创建时间戳备份；Graphify 仍是外部依赖，不纳入本包的 `manifest.yaml`。

### Cursor

```bash
bash scripts/install.sh skills --copy --replace --target ~/.cursor/skills
```

### Claude Code App（推荐目录）

完整用户级 profile（Skills、配对 config、`CLAUDE.md`、MCP），不写项目 `.claude/`，也不安装 Graphify：

```bash
bash scripts/install.sh skills --copy --replace --target ~/.claude/skills
bash scripts/install.sh config --copy --replace --target ~/.claude/config
bash scripts/install.sh agents --apply --agents-home ~/.claude --document-name CLAUDE.md --no-hooks-feature
bash scripts/install.sh claude-merge --mcp-overwrite --mem0-url https://example.test/mem0
```

TTY 交互向导选择 `3`（或与其它宿主组合，如 `1 3`）即可一次完成推荐安装。Windows 对等：`scripts\install.cmd` / `pwsh -File scripts\install.ps1`（同一组件序列与标志）。更新时对上述目标重新 copy/merge；重启 Claude Code 会话后生效。

### MiniMax Code 与 WorkBuddy

无参数运行 `bash scripts/install.sh`，选择 `4` **MiniMax Code（mcode）**、`5` **WorkBuddy**，
或 `4 5` 同时安装。Windows 使用 `scripts\install.cmd`，菜单和组件保持对等。
请先安装宿主应用；这里安装的是工作流配置，应用安装与登录由各自官方工具负责。

| 宿主 | Skills / 配套默认配置 | 全局规则 | 用户级 MCP |
| --- | --- | --- | --- |
| MiniMax Code | `~/.minimax/skills` / `~/.minimax/config` | `~/.minimax/AGENTS.md` | 先沿用已有 `mcp.json`，其次 `mcp/mcp.json`；缺失时创建 `mcp.json` |
| WorkBuddy | `~/.codebuddy/skills` / `~/.codebuddy/config` | `~/.codebuddy/CODEBUDDY.md` | 优先已有 `.mcp.json`，其次 `mcp.json`，再 `~/.codebuddy.json`；缺失时创建 `.mcp.json` |

MiniMax Code 数据目录优先使用 `MINIMAX_DATA_DIR`、其次 `MAVIS_DATA_DIR`；命名 profile 可设置
对应数据目录后安装。WorkBuddy 支持 `CODEBUDDY_CONFIG_DIR`；此时配置写入该自定义目录。
`config/` 仅放本包 Skill 默认配置，保留宿主的 `config.yaml` / `settings.json`。
这两个宿主采用原生 `type: stdio/http` MCP 字段，保留其它服务器、headers 和用户配置；
推荐安装不写项目文件、Codex hooks 或 Graphify Skill。WorkBuddy 接入使用官方说明的
代码开发配置兼容机制，配置后重启宿主并确认 Skills/MCP 加载状态。

只预览 MCP 合并（不创建目录或备份）：

```bash
bash scripts/install.sh minimax-merge --dry-run --mcp-keep
bash scripts/install.sh workbuddy-merge --dry-run --mcp-keep
```

确认后使用 `--apply`；Mem0 地址用 `--mem0-url URL`，已有服务器的策略用 `--mcp-keep` 或
`--mcp-overwrite`。组件支持 `--minimax-home PATH` / `--workbuddy-home PATH`、`--mcp-file PATH`
和 `--backup-dir PATH`；环境变量用于完整安装的目录覆盖。Windows 对等示例：

```powershell
scripts\install.cmd minimax-merge --dry-run --mcp-keep
scripts\install.cmd workbuddy-merge --dry-run --mcp-keep
```

配置依据：[MiniMax Code 源码与说明](https://github.com/MiniMax-AI/minimax-code)、
[WorkBuddy 用户级配置兼容](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Setting)、
[CodeBuddy MCP 文件优先级](https://www.codebuddy.cn/docs/cli/mcp)。

### Google Antigravity

运行 `bash scripts/install.sh` 或 `pwsh -File scripts/install.ps1`，在向导中选 `6`。Antigravity App、CLI 和 IDE 共用 `~/.gemini/config/` 下的安装内容。

| 内容 | 相对路径 |
| --- | --- |
| 本包 Skills | `skills/<name>/SKILL.md` |
| Skill 配套默认配置 | `config/` |
| 全局规则 | `rules/ai-workflow-global.md`，由全局模板生成，始终启用 |
| MCP | `mcp_config.json` |

独立规则文件与已有的 `AGENTS.md`、`GEMINI.md` 和个人规则共同加载。更新时，安装器把旧版包规则和需要更新的配置备份到 `~/.gemini/config/.ai-workflow-backups/`。项目级工作流沿用项目的 Trellis 配置。[Google 配置发现](https://antigravity.google/docs/customization-discovery/) · [Google 规则](https://antigravity.google/docs/rules)

预览规则和 MCP 合并可以运行以下命令。

```bash
bash scripts/install.sh agents --dry-run --antigravity-rule
bash scripts/install.sh antigravity-merge --dry-run --mcp-keep
```

```powershell
pwsh -File scripts/install.ps1 agents --dry-run --antigravity-rule
pwsh -File scripts/install.ps1 antigravity-merge --dry-run --mcp-keep
```

Mem0 需要在向导中填写地址，或通过 `--mem0-url URL` 提供。已配置的 MCP 按 `--mcp-keep` 保留设置和地址。Antigravity 合并组件支持用 `--antigravity-home PATH` 指定配置根，也可用 `--mcp-file PATH` 指定确切文件。[Google MCP 配置](https://antigravity.google/docs/mcp)

安装后可在 App 的 Customizations 中确认来源，或在 CLI 运行 `/skills reload` 后查看 `/skills`。[Google Skills](https://antigravity.google/docs/skills)

### Codex CLI 独立目录（仅在不使用 App 共享目录时）

```bash
bash scripts/install.sh skills --copy --replace --target ~/.codex/skills
```

Codex 可能同时发现 `~/.agents/skills` 与 `~/.codex/skills`。同一组 Skill 只选择一个目录；本包对 Codex App 默认使用 `~/.agents/skills`，对应配置目录是 `~/.agents/config`。安装器发现另一目录存在同名 Skill 时会阻止写入；显式 `--prune-other-root` 会核对真实 Skill 身份，先备份再移走另一目录中的本包同名 Skill。目录名称相同但元数据缺失、损坏或声明其他身份时，先报告冲突，不替换或清理。

### 与 Matt Pocock Skills 共存

本包的工程 Skills 已内置 Trellis 适配，并提供显式、可选的 `setup-matt-pocock-skills`。
已有适配版不需要再次 setup；只有第三方 Skill 确实需要项目兼容配置时，才按项目
现有规则创建 `docs/agents/` 桥接入口。任务、PRD 和质量门始终由原生 Trellis 管理。
Codex 项目入口优先使用 `AGENTS.md`；非 Trellis 项目沿用自己的工作流。

如果之前通过第三方安装器安装了这些同名 Skills，显式接管其更新登记：

Codex/Cursor 的推荐完整安装向导会在安装 Skills 时，针对已有登记文件单独询问是否
接管本包名称（默认不接管）。确认覆盖 Skills 不等于确认接管第三方更新登记；拒绝接管
或跳过 Skills 时保留原登记。

```bash
bash scripts/install.sh skills --dry-run --replace --adopt-skill-lock --target ~/.agents/skills
bash scripts/install.sh skills --copy --replace --adopt-skill-lock --target ~/.agents/skills
# PowerShell peer
pwsh -File scripts/install.ps1 skills --copy --replace --adopt-skill-lock --target ~/.agents/skills
```

`--adopt-skill-lock` 对标准的 `~/.agents/skills`、当前 `CODEX_HOME/skills` 和
`~/.cursor/skills` 使用第三方共享的 `~/.agents/.skill-lock.json`；设置了
`XDG_STATE_HOME` 时使用其下的 `skills/.skill-lock.json`。自定义目标继续使用目标目录
上一级的 `.skill-lock.json`。安装器先备份，再移除 manifest 中同名 Skills 的第三方
更新登记；其他 Skill、顶层元数据和偏好保持原样。
没有该参数时不改 lock；缺少 lock 或没有同名条目时不写入。格式错误或符号链接会在替换
Skills 前报错；接管失败会回滚本组件。接管后使用本包安装器更新这些名称。
再次显式执行上游的全量安装仍可能覆盖适配版，应只选择不重名的 Matt Skills。
接管只修改共享登记，不自动同步或删除其他宿主目录里的 Skill 副本。Bash 与 PowerShell
共享路径和 JSON 语义；重复键、非普通文件和损坏数据在写入前拒绝。

setup 会预览并备份项目文件，更新已有入口，保留 managed block。它不自动迁移旧的
`GLOSSARY.md` / `docs/adr/` 内容，也不更改全局 MCP/hooks 或自动创建远端标签。

旧版本的 `openspec`、`review`、`release` 和 `karpathy-guidelines-zh` 不在当前 manifest 中，普通更新不会删除它们。`grill-with-docs`、`grilling`、`domain-modeling` 已恢复为当前技能，按普通冲突/备份替换处理，`--prune-legacy` 不会清理它们。先预览，再用显式 `--prune-legacy` 备份并移除上述四个旧技能；若两处都曾安装，需要分别处理：

```bash
bash scripts/install.sh skills --dry-run --prune-legacy --target ~/.agents/skills
bash scripts/install.sh skills --copy --replace --prune-legacy --prune-other-root --target ~/.agents/skills

bash scripts/install.sh skills --dry-run --prune-legacy --target ~/.codex/skills
bash scripts/install.sh skills --copy --replace --prune-legacy --target ~/.codex/skills
```

### 本地开发（link）

在源码仓库内改 Skill 后即时生效，但删除源码目录会导致安装失效：

```bash
bash scripts/install.sh skills --link --replace --target ~/.agents/skills
```

### 安装全局 AGENTS 模板

以下命令会替换 AI 工具目录中的 `AGENTS.md`；已有文件会先备份。对 Codex 目录执行 `--apply` 时，脚本保留 `config.toml` 和 hook 设置；若非空 `AGENTS.override.md` 优先生效，会明确提示并保留它：

```bash
bash scripts/install.sh agents --dry-run --agents-home ~/.codex
bash scripts/install.sh agents --apply --agents-home ~/.codex
```

### 显式安装默认配置

配置独立安装，避免意外修改现有配置。目标已存在时，需同时给出 `--replace`：

```bash
bash scripts/install.sh config --dry-run --target ~/.agents/config
bash scripts/install.sh config --copy --replace --target ~/.agents/config
```

### 脚本参数

| 参数             | 说明                                                                                       |
| -------------- | ---------------------------------------------------------------------------------------- |
| `deps`         | 支持 `--dry-run` / `--apply`；只安装缺失的 GitNexus/Trellis/Graphify CLI并验证可用性 |
| `skills`       | 支持 `--dry-run`、`--copy` / `--link`、`--replace`、`--adopt-skill-lock`、`--prune-legacy`、`--prune-other-root`、`--target PATH`、`--backup-dir PATH` |
| `graphify`     | 支持 `--dry-run` / `--apply`、`--replace`、`--backup-dir PATH`；只写 `~/.agents/skills/graphify` |
| `agents`       | 支持 `--dry-run` / `--apply`、`--agents-home PATH`、`--backup-dir PATH`；`--codex-home` 是兼容别名 |
| `config`       | 支持 `--dry-run`、`--copy` / `--link`、`--replace`、`--target PATH`、`--backup-dir PATH`       |
| `codex-merge`  | `--mcp-keep` / `--mcp-overwrite`、`--recallium-url`、`--mem0-url`、`--codex-home PATH`、`--replace`；兼容接受但忽略 `--project-root` / `--skip-project` |
| `cursor-merge` | 同上，另支持 `--mcp-file`；不修改项目根 `AGENTS.md` |

## 安装后目录结构

各组件独立安装。例如：

```text
~/.agents/
├── config/                 # 仅执行 config 组件后存在
└── skills/
    ├── memory/
    ├── gitnexus/
    ├── grill-me/
    ├── tdd/
    ├── diagnosing-bugs/
    ├── codebase-design/
    ├── resolving-merge-conflicts/
    ├── setup-matt-pocock-skills/
    ├── humanizer/
    └── graphify/              # 仅执行 graphify 组件后存在
```

Skill 优先通过 `../../config/effective_config.py` 读取已校验并合并的有效配置；helper 不存在时
才按各 Skill 的保守降级规则读取 `../../config/defaults.yaml`。源码仓库对应路径为
`AI-workflow-V1/config/`。

## 更新与重装

在源码目录拉取最新后，对实际使用的目标重新 copy 安装。Codex App 只更新 `~/.agents/skills`；不要再把同一组 Skill 复制到 `~/.codex/skills`：

```bash
git pull
bash scripts/install.sh skills --copy --replace --target ~/.cursor/skills
bash scripts/install.sh skills --copy --replace --target ~/.agents/skills
```

安装完成后重启 Codex App 或新开 Cursor 会话。

## AGENTS 规则用法

全局规则模板位于 `agents/` 目录的 [AGENTS.global.md](agents/AGENTS.global.md)：`agents --apply` 写入 Codex 的 `AGENTS.md`；`agents --apply --document-name CLAUDE.md --no-hooks-feature` 写入 Claude 的 `CLAUDE.md`；`cursor-merge`（含显式 `--project-root`）据此动态生成项目 `.cursor/rules/ai-workflow-global.mdc`。项目根目录的 `AGENTS.md` / `CLAUDE.md` 由 Trellis 初始化和更新时维护，不应以全局模板直接覆盖。[AGENTS.project.md](agents/AGENTS.project.md) 是通用项目补充模板，按目标项目需要手动合并到 Trellis 管理区之外。

项目专属规则（如 EGM 的分层、Git 格式、`egm_docs` 等）应在**该项目仓库**内维护 `AGENTS.md`；Trellis 项目将这些规则追加到 Trellis Managed Block 之外。GitNexus 流程由对应 Skill 承担，索引块由项目内 GitNexus CLI 注入。

[AGENTS-egm.md](agents/AGENTS-egm.md) 位于 `agents/` 目录，是 EGM 项目补充规则的参考模板；它不会由全局 `agents` 安装器自动写入，避免把 EGM 约束注入其他项目。同步时只更新目标 EGM 根 `AGENTS.md` 中 Trellis Managed Block 之外的项目补充内容；覆盖既有内容前必须先备份为 `AGENTS.md.<UTC 时间戳>.bak`。目标项目中的项目规则仍是运行时事实来源，本仓库模板不会自动覆盖它。

## 项目级配置覆盖

在**目标项目**根目录创建 `hogen-codex.yaml`，与包内 `config/defaults.yaml` 合并（项目值优先）。示例：

```yaml
change_policy:
  require_impact_analysis_before_symbol_edit: true
```

输出合并结果或读取单个配置键：

```bash
python3 config/effective_config.py --project-root /path/to/your/project
python3 config/effective_config.py --project-root /path/to/your/project \
  --get change_policy.require_impact_analysis_before_symbol_edit
```

`config/consumers.yaml` 登记每个公开配置键的实际消费者；包校验会拒绝未登记或未知的键。

## Trellis 任务与质量检查

Trellis 项目使用本项目的 `.trellis/scripts/task.py` 管理任务；规划完成时用
`task.py validate <任务目录>` 检查上下文引用。实现稳定后运行项目原生
`trellis-check` 和受影响范围的真实检查命令，在当前任务中记录命令、结果与未覆盖范围。
归档前逐项核对验收标准和证据。CI 直接运行本包 Skill 校验与单元测试。

## 校验 Skill 包

在仓库根目录：

```bash
python3 scripts/validate-all-skills.py
```

## Trellis 集成（可选）

本包提供一个可选的 Trellis 兼容迁移包，详情见 [trellis/README.zh-CN.md](trellis/README.zh-CN.md)。

- 存在 `.trellis/` 的项目：Trellis 是唯一工作流。`grill-me` 只在用户显式调用时进行无状态澄清，结束后由 Trellis 把确认结论写回当前 PRD 和既有 `.trellis/spec/`。TDD 用于需要测试证明的行为变化；Diagnosing Bugs、Codebase Design、Resolving Merge Conflicts 只作为当前 task 内的能力，由原生 `trellis-check` 负责质量检查。GitNexus 仅在项目规则明确要求或高影响变更时做影响/范围检查；局部低风险提交使用标准 Git 检查与相关测试。
- 不存在 `.trellis/` 的项目：继续使用该项目既有的实施工作流。
- 迁移工具默认仅预览；执行 `agents --apply` 时只更新全局指导文档中的 `AI-WORKFLOW` 管理块（Antigravity 为独立规则文件 `rules/ai-workflow-global.md`），保留块外用户自定义规则、`config.toml` 与原生 hook 设置，不会覆盖 MCP、插件或其他配置。

## MCP 与外部依赖

本包包含 Codex TOML 与 Cursor/Claude/MiniMax Code/WorkBuddy/Antigravity JSON 的 MCP 合并模板；安装器按宿主格式增量合并，不会
把一套格式复制到另一宿主。Claude 与 MiniMax Code / WorkBuddy / Antigravity 共用 JSON MCP 合并驱动，只改 `~/.claude.json` 的 `mcpServers`，保留其它用户状态字段；MCP 备份按需执行，仅在实际发生变更（`UPDATED`）时生成时间戳 `.bak`，`UNCHANGED` 不产生冗余备份。
所有六个宿主的 Recallium 与 Mem0 模板均采用显式占位（`__RECALLIUM_URL__` / `__MEM0_URL__`），不硬编码私人服务地址；首次安装可通过 `--recallium-url URL`、`--mem0-url URL`（例如 `https://recallium.example.com/mcp`）或在 TTY 向导中按提示输入启用，未提供时自动跳过。

TTY 一键安装会分别读取所选宿主的现有 MCP 配置。对本包管理且已有 URL 的 MCP，
安装器逐项询问沿用或替换，直接回车默认沿用。
非交互组件调用不读取输入，继续由 `--mcp-keep`、`--mcp-overwrite` 和 `--mem0-url` 明确控制。

安全策略：远端 MCP URL 必须使用 HTTPS；`localhost`、`127.0.0.1`、`::1` 以及标准私有
IPv4/IPv6 地址允许明文 HTTP，用于本机或可信局域网内的自托管服务。不安全 URL 会在目标文件修改前失败。

- **memory**：Recallium / Mem0（见 `skills/memory/references/memory-backends.md`）
- **gitnexus**：GitNexus MCP；EGM 等项目需先索引
- **graphify**：可选第三方图谱 CLI/Skill；普通源码查询无需先建图

Skill 不可用时须明确说明限制，不得虚报已执行工具结果。

## 变更与第三方归属

- 未发布变更见 [CHANGELOG.md](CHANGELOG.md)。
- AI Hero 改编内容及保留的历史归属声明见
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。该说明不为本仓库其他内容指定许可证。

## Skill 冲突检查与原生入口

安装器使用同一严格 catalog 解析 `manifest.yaml`，拒绝重复、非法或越界名称，以及
目录名与 frontmatter.name 不一致的源 Skill。执行前检查目标内别名和 Codex 旧发现根；
无效父目录不会遮住嵌套 Skill。待覆盖或迁移的同名目录必须有匹配的有效身份，
缺失、损坏或不同身份的元数据会阻止写入。
发现冲突先停止，列出准确路径。`--replace` 不会顺手删除别名。
`--prune-other-root` 只迁移包管理名称；独立 legacy 名称仍需单独的 `--prune-legacy`。

```bash
bash scripts/install.sh audit-skills --host codex --host cursor --json
bash scripts/install.sh audit-skills --host minimax --host workbuddy --require-current --require-complete
# PowerShell 对应入口
pwsh -File scripts/install.ps1 audit-skills --host codex --json
```

Cursor 和 MiniMax 会跨读其他宿主的 Skill 根。审计按每个宿主的真实发现集合比较
Skill 名称和有效载荷，报告同源副本与内容冲突；同目录别名和 Codex 多重定义单独判为冲突。
完整安装结束前自动执行所选宿主冲突检查。检查范围是本包 manifest，其他 Skill 的格式
问题单列告警并保留。`--require-current` 检查已安装版本漂移；`--require-complete` 同时
检查是否可发现全部包管理能力。不要将第三方插件的相似用途当成自动删除授权。

| 宿主 | 复盘入口与发现边界 |
| --- | --- |
| Codex | `$retro` 或 `/skills`；桌面菜单显示依当前版本。优先 `~/.agents/skills`，避免旧 `.codex/skills` 同名副本 |
| Cursor | `/retro`；跨读 `.agents/.cursor/.claude/.codex` 的用户/项目 Skill 根 |
| Claude Code | `/retro`；使用 `.claude/skills`，全局指导为 `CLAUDE.md` |
| MiniMax Code | 使用原生 Skill 列表/命令；读取 dataDir 及兼容根，内建命令优先。显式调用约束同时写在 Skill 正文中 |
| WorkBuddy / CodeBuddy | 使用原生 Skill 入口（CodeBuddy CLI 为 `/retro`）；配置按原生文件优先级选择 |
| Antigravity | App 和 IDE 的 Customizations、CLI 的 `/skills`。审计包括共享目录和原生个人兼容目录，`--require-complete` 检查共享目录 |

`retro` 与原生 `trellis-break-loop` 复用同一次分析；排障、代码审查、交接继续由各自主入口负责。
`grill-me` 保留双平台显式调用元数据和正文约束。各宿主的发现、执行、hook 信任及实际事件
触发属于不同验收层级，不能只凭文件复制就宣称全部生效。

Codex/ Cursor 的 hooks 采用增量合并，只更新已识别的包 handler 和脚本；混合组里的用户
handler、其他事件和脚本均保留。脚本所有权指纹记录于 `hooks/.ai-workflow-managed.json`；
未知或被个人改写的同名脚本会阻止替换，组件回滚到备份。`--dry-run` 不创建宿主目录。

MCP 合并保留原生格式语义及无关字段。Codex 支持引号/注释表头、dotted keys、独立 inline
server 和 nested tables；整体 closed inline `mcp_servers = {...}` 需要增改时会安全拒绝，
应先将其展开为原生 server tables。WorkBuddy JSONC 的 keep 操作不改字节，实际更新会
规范化为标准 JSON（保留数据、不保留注释）。所有写入前后均校验结构。

兼容契约来源：[Codex Skills](https://learn.chatgpt.com/docs/build-skills)、
[Codex Hooks](https://learn.chatgpt.com/docs/hooks)、[Cursor Skills](https://cursor.com/docs/skills)、
[Cursor Hooks](https://cursor.com/docs/hooks)、[Claude Skills](https://code.claude.com/docs/en/skills)、
[MiniMax discovery](https://github.com/MiniMax-AI/minimax-code/blob/da22f11c55d4748155d7162c1030414228a00565/packages/local-runtime/src/skills/roots.ts)、
[WorkBuddy 配置](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Project)。
