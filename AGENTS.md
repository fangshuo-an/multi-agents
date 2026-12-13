# AGENTS.md

## Godot 引擎环境

本项目使用的 Godot 引擎版本为 **Godot 4.8 (stable, win64)**，本地路径位于：

- 安装目录：`D:\workbench\Godot_v4.8-stable_win64`（已加入当前用户的 `PATH` 环境变量）
- 快捷命令：`godot`（对应目录内的 `godot.cmd`，转发到 `Godot_v4.8-stable_win64_console.exe`）
- 命令行可执行文件（适合终端运行、脚本校验、headless 测试等，可输出标准日志）：
  `D:\workbench\Godot_v4.8-stable_win64\Godot_v4.8-stable_win64_console.exe`
- 图形界面 / 编辑器可执行文件：
  `D:\workbench\Godot_v4.8-stable_win64\Godot_v4.8-stable_win64.exe`

## 使用约定

- 在终端或自动化任务中，可直接调用 `godot`（例如 `godot --version`、`godot --headless --path .`）；若当前会话尚未刷新环境变量或找不到 `godot`，请回退使用上述完整路径 `Godot_v4.8-stable_win64_console.exe`。
- 编写 GDScript、场景配置及调用 API 时，以 **Godot 4.8** 的语法与特性为准。

## 双 Agent 协作协议（文件总线模式）

本项目采用**单主控 + 单执行**的分工协作，通过仓库内的 `.agents/` 目录交换任务与交付信息，不依赖手动复制粘贴：

- **规划与验收 Agent（Architect / Antigravity）**：负责架构设计、需求拆解、编写任务卡、代码审查与 Godot 命令行验证；默认不直接修改业务代码（除非用户明确要求）。
- **执行 Agent（Executor / DeepSeek Harness）**：严格按 `.agents/TASK.md` 实施代码修改、执行约定自检，并将结果写入 `.agents/REPORT.md`。

### 文件读写权限（单写者原则）

| 文件路径 | 写入方 | 读取方 | 用途 |
| --- | --- | --- | --- |
| `.agents/TASK.md` | 仅 Architect | Executor | 当前任务卡（目标、文件白名单、接口契约、验收标准、返工意见） |
| `.agents/REPORT.md` | 仅 Executor | Architect | 当前任务的交付报告、变更清单、自测结果与阻塞说明 |
| `.agents/HISTORY.md` | 仅 Architect | 双方 | 已验收任务的精简记录，供跨任务查阅上下文 |

### 执行 Agent（DeepSeek Harness）工作规范

当收到类似「执行 `.agents/TASK.md`」的指令时，请按以下顺序操作：

1. 阅读本文件（`AGENTS.md`）、`.agents/TASK.md`，必要时查阅 `.agents/HISTORY.md` 了解背景。
2. **严格遵守 `.agents/TASK.md` 中的「文件白名单」与「约束条件」**；若发现必须修改白名单之外的文件或需求存在歧义，不要擅自扩大范围，在 `.agents/REPORT.md` 中将状态标为 `BLOCKED` 并说明原因。
3. 若 `.agents/TASK.md` 中「状态」为 `NEEDS_FIX`，优先逐条处理「审查与返工意见」章节中的问题。
4. 代码修改完成后，尽量按任务卡中的验收命令自检（如使用 `godot --headless` 检查脚本语法/运行结果）。
5. 覆盖更新 `.agents/REPORT.md`（保留其标准模板结构），清晰列出改动文件、实现摘要、自测输出及遗留问题。
6. **不要修改 `.agents/TASK.md` 和 `.agents/HISTORY.md`**。

### 规划与验收 Agent（Architect）工作规范

1. 派发任务时，更新 `.agents/TASK.md`，明确任务编号、目标、文件白名单、Godot 4.8 接口/节点契约与可执行的验收标准，将状态设为 `READY`。
2. 收到用户「查收 / 验收」指令后，读取 `.agents/REPORT.md`，审查变更代码，并运行 Godot headless 验证。
3. 验收不通过时：将状态更新为 `NEEDS_FIX`，把具体错误日志和修改要求写入 `.agents/TASK.md` 的「审查与返工意见」区。
4. 验收通过时：将状态更新为 `DONE`，并把本次改动摘要追加到 `.agents/HISTORY.md`。
