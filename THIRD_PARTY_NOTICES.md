# 第三方归属说明

## Karpathy-inspired guidelines

历史版本的 `skills/karpathy-guidelines-zh/` 及相关行为约束基于或改编自
`twj515895394/andrej-karpathy-skills-12`。该独立 Skill 已于 2026-10-02 从当前安装清单和源码移除。
保留本归属说明供历史版本及仍保留的衍生约束核对：

- 历史版本的 `skills/karpathy-guidelines-zh/`
- 相关 Cursor 规则和行为约束说明

上游地址：<https://github.com/twj515895394/andrej-karpathy-skills-12>

上游 README 声明许可证为 MIT。2026-07-16 核对上游仓库时，其根目录文件列表未显示独立的
`LICENSE` 文件，因此本说明仅如实记录上游公开声明和内容来源，不补写或推断缺失的许可证
正文。重新分发相关衍生内容前，应再次核对上游当前许可证材料。

## Matt Pocock Skills

2026-10-05 新增的 11 个 Trellis 适配技能基于上游固定提交
`24fe0ef7737efae15c87225755e9f6f5965e4888`：`grill-with-docs`、`grilling`、
`domain-modeling`、`to-spec`、`to-tickets`、`wayfinder`、`research`、`prototype`、
`implement`、`code-review`、`handoff`。原路径与 SHA-256 记录在
`skills/aihero-provenance.json`；每个新技能目录包含上游 MIT `LICENSE`，随完整目录安装。
适配保留实际能力，任务输出归 Trellis，不自动提交或创建外部 tracker，也不强制特定平台 Agent。

以下继续记录原有四个适配技能的来源：

本仓库以下内容基于或改编自 `mattpocock/skills` 提交
`c55ee46073ed923f86ce59a5eb3b6d895095d1b7`：

- `skills/grill-me/`
- `skills/diagnosing-bugs/`
- `skills/codebase-design/`
- `skills/resolving-merge-conflicts/`

上游地址：<https://github.com/mattpocock/skills>

上游许可证为 MIT。上述内容已增加 Trellis 工件所有权、Git 授权和影响分析边界。

`skills/setup-matt-pocock-skills/` 另参考本机已安装的 Matt Pocock setup Skill 的配置职责，
重新编写为保留既有工作流的兼容入口。任务与领域文档模板已改为 Trellis 路径，Codex
项目入口改为优先 `AGENTS.md`。本次未核实该已安装 setup 对应的上游提交，不将其归入
上面所列提交的版本范围；沿用以下 Matt Pocock 归属声明。

```text
MIT License

Copyright (c) 2026 Matt Pocock

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Humanizer

`skills/humanizer/` 包含 Humanizer 4.0.0 的 `SKILL.md`、`agents/openai.yaml` 和 `LICENSE`。
三个文件均来自同一上游提交，按 MIT 许可证随 Skill 目录分发。
[blader/humanizer @ a32f244](https://github.com/blader/humanizer/tree/a32f24407364c74c812b43c15926d638bee1e072)

本说明不为 AI-workflow-V1 仓库中的其他内容指定、变更或推断许可证。
