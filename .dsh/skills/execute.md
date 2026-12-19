---
name: execute
description: 执行 .agents/TASK.md 的任务卡，按白名单实施、记录验证证据并在 .agents/REPORT.md 交付或上报阻塞
whenToUse: 用户希望按仓库的双 Agent 协议执行当前任务卡时
---

# 执行当前任务卡（Executor 流程）

本入口只保留指向，完整流程与约束以 `.agents/skills/execute/SKILL.md` 和 `docs/agents/dual-agent.md` 为准：

- 执行步骤、返工与自修规则见 `.agents/skills/execute/SKILL.md`。
- 文件总线、轮次、阻塞原因与证据记录见 `docs/agents/dual-agent.md`。
- 报告结构按 `.agents/templates/REPORT.md`；任务卡 `.agents/TASK.md` 只读，不得修改。
