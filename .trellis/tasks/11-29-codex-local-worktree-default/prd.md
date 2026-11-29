# Codex 默认沿用当前工作目录

## 目标

减少 Codex 日常任务自动创建 Git 工作树的情况。

## 需求

- 在全局分发模板中明确 Codex 默认使用聊天选定的工作目录。用户可明确授权创建额外工作树或把聊天移交到新工作树。
- 现有目录有未提交改动时，按任务范围操作并保留用户已有修改。
- 核对桌面端的自动创建选项和仓库覆盖规则，说明当前版本的设置路径。

## 验收

- [x] 工作目录默认行为和额外创建的授权条件在全局模板中有明确表述。
- [x] 使用临时 Codex home 验证现有安装入口交付新的模板正文。
- [x] 桌面端操作说明与本机已安装版本的设置标签一致。

## 验证范围

- 比对模板差异并执行临时目录中的模板安装检查。
- 通过本机客户端的设置定义核对产品行为。桌面端创建偏好由用户在界面保存，界面端到端验收须在保存后进行。

## 验证结果

### 需求

- 全局分发模板明确沿用聊天选定的工作目录，并覆盖 Git 命令、宿主工具和移交到新工作树三个入口。
- `python3 -B -m unittest discover -s tests -p 'test_trellis_tools.py' -v` 通过 11 项检查。临时 Codex home 的安装结果与模板正文逐字节一致。
- 本机桌面端 26.1120.50957 的设置定义包含 `Worktrees → General → Create worktrees for edits`。选项包括 `Never create` 和 `Ask when needed`，`Repository rules` 可以覆盖全局选择。全局创建偏好的代码默认值是 `ask`，代理权限为只读，本机可读取的配置中无已保存的创建偏好。界面没有访问权限，保存与新聊天实测待验证。当该选项未显示时，可在新聊天中选 `Work locally`。[Codex 运行环境](https://learn.chatgpt.com/docs/environments/modes)

### 规范

- `task.py validate` 通过。Trellis 使用 Codex inline 配置，本任务采用轻量 PRD。
- `git diff --check -- agents/AGENTS.global.md` 通过。改动位于现有 Git 规则一节，按[指令范围约定](../../spec/decisions/codex-instruction-skill-boundaries.md)在分发源集中维护。
- `git worktree list --porcelain` 在排查前后均只返回本仓库的主工作目录。模板将在明确安装后进入宿主的实际指令文件。
