---
name: execute
description: 执行 .agent/TASK.md 的任务卡：读 AGENTS.md 与 TASK.md，按文件白名单改代码、Godot 4.8 headless 自检，最后覆盖写 .agent/REPORT.md
whenToUse: 用户希望按仓库的双 Agent 协议执行当前任务卡时
---

# 执行当前任务卡（Executor 流程）

1. 先读 `AGENTS.md` 与 `.agent/TASK.md`；需要背景时读 `.agent/HISTORY.md`（只读）。
2. `Status` 为 `IDLE` 或第 1 节没有任何实质内容时，直接回复「暂无待执行任务」，不要改任何代码，也不要写 REPORT。
3. `Status` 为 `NEEDS_FIX` 时，先逐条处理「5. 审查与返工意见」，再走后续步骤。
4. 严格限定在「2. 文件白名单」内改动。需要白名单外的文件，或需求有歧义时，不要擅自扩大范围：把 `.agent/REPORT.md` 状态写为 `BLOCKED` 并说明原因。
5. 按 `.agent/TASK.md` 的「4. 验收标准与验证命令」自检；Godot 4.8 用
   `godot --headless --path . --check-only`（或任务卡指定的命令），保留原始输出摘要。
6. 覆盖更新 `.agent/REPORT.md`，保留其标准模板结构：改动文件、实现摘要、自测输出、遗留问题与阻塞说明。
7. 不要修改 `.agent/TASK.md` 和 `.agent/HISTORY.md`。

额外参数会紧跟在 `/execute` 之后，作为本次执行的补充说明处理。
