# 变更记录

## 未发布

### 新增

- 显式、可选的第三方 Skill 项目配置入口 `setup-matt-pocock-skills`；现有适配版无需重复 setup。
- Bash/PowerShell 对等的 `--adopt-skill-lock` 接管，独立确认并保留备份及无关登记。

- 平台无关的有效配置输出与公开配置键消费者校验。
- 原生 Trellis 任务与上下文校验，以及按任务风险选择的质量验证。
- Ubuntu、macOS 的 Skill 校验和 Python fixture 测试；Windows 的 PowerShell 安装回归。
- Trellis 兼容的 `diagnosing-bugs`、`codebase-design`、`resolving-merge-conflicts` 能力型 Skill。
- Claude Code App 用户级安装 profile：`claude-merge`、交互多选（Codex/Cursor/Claude）、`~/.claude/CLAUDE.md` 与 `~/.claude.json` MCP 合并（bash / PowerShell 对等）。
- MiniMax Code 与 WorkBuddy 原生安装 profile，以及五宿主的发现路径说明。
- `retro` 复盘 Skill 与 `humanizer` 文本润色 Skill（含 `references/patterns.md` 渐进披露拆分）；manifest 共 21 项。
- Google Antigravity 宿主支持（向导选项 `6`、`antigravity-merge`、`agents --antigravity-rule`、`~/.gemini/config` 发现与审计）。
- 共享严格 Skill catalog、安装前身份检查及 `audit-skills` 冲突/漂移/完整性检查。
- `install-agents` 支持 `AI-WORKFLOW` 管理块局部刷新（保留用户块外自定义规则、畸形标记失败关闭、幂等无变更跳过备份）。
- 安装脚本统一 Python 解释器解析（支持 `AI_WORKFLOW_PYTHON` 与仓库 `.venv` 自动回退）及 `--recallium-url` 显式端点参数。

### 变更

- 全 6 宿主 Recallium/Mem0 模板统一采用显式占位（`__RECALLIUM_URL__` / `__MEM0_URL__`），从公开模板与文档移除硬编码私人域名；远端 URL 强制 HTTPS，HTTP 仅允许明确的回环、RFC1918 和 IPv6 ULA 地址，升级默认保留已有 MCP 地址。
- `install-claude-merge.{sh,ps1}` 收敛为 `install-json-mcp.{sh,ps1}` 薄壳包装；MCP 备份改为按需原子执行（`UNCHANGED` 不再产生多余 `.bak`）。
- Windows CI（`windows-ps-install`）由手工白名单改为全量跨平台与 PowerShell 测试发现，并同步运行 Skill 包校验。
- Memory、GitNexus 读取统一有效配置；全局指导、Skills 与原生 Trellis 入口共享职责和授权边界。
- Trellis 保持唯一任务、工件和最终检查来源；审查分别报告 Spec/Standards，检查通过不自动授权提交或归档。
- `grill-me` 保持显式、无状态访谈；`grill-with-docs` 处理获授权规划中的未决问题；已确认需求不重复访谈。
- 交互安装菜单支持多选（`1` Codex / `2` Cursor / `3` Claude / `4` MiniMax / `5` WorkBuddy / `6` Antigravity）；仅选择含 Cursor 时询问 project-root。
- `agents` 支持 `--document-name`、`--antigravity-rule` 与 `--no-hooks-feature`。
- `agents` 只更新指导文档管理块（Antigravity 为独立规则文件），保留原生设置、块外自定义规则和有效 override；hooks 按受管身份合并并保留外部处理器，原生信任审核由宿主负责。

### 修复

- 拒绝锁文件重复 JSON 键，避免独立登记丢失；自定义 symlink/dot 目标保留调用者的相邻锁路径。
- 锁接管支持 Windows Python 3.10–3.12，并补齐 CI 缓存依赖与失败诊断。

- `config-check.sh` 不再把嵌套 MCP TOML 节误报为服务器名。
- 修正文档中的 MCP 内容说明、配置路径和运行时依赖。
- Codex MCP 合并解析合法 TOML 形式并保留无关配置；WorkBuddy 支持 JSONC，keep 模式保持原字节。
- 同名目录替换/迁移校验实际 Skill 身份，阻止别名冲突和误删独立能力；无效父目录不再隐藏嵌套 Skill。
- 原生实现、审查、继续、复盘和 GitNexus 入口不再强制重复规划、固定全量检查、写入或自动 Git 动作。

> 本节记录尚未发布的工作区变更；`manifest.yaml` 版本仍为 `3.0.0`。
