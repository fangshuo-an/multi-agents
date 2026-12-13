---
name: task
description: >-
  Plan a feature, bugfix, or refactor request and dispatch it as a task card in
  .agents/TASK.md for the executor agent (DeepSeek Harness), without editing any
  business code directly.
---

# Dispatch Task (`/task`)

当用户通过 `/task` 提出开发需求、Bug 修复或重构请求时，你作为 **Architect（规划与派发 Agent）**，只负责分析设计与派发任务卡，**严禁直接新建或修改任何项目业务代码文件**（如 `.gd`、`.tscn`、`.tres`、`project.godot` 等）。

## 执行步骤

1. **检查上下文**：阅读 `.agents/TASK.md`、`.agents/HISTORY.md`，并按需只读查看相关源码/场景，确定下一个递增的 `Task ID`（如 `T-001`、`T-002`）。
2. **确认与拆解**：结合 `AGENTS.md` 中的 **Godot 4.8** 规范设计实现方案；若存在影响架构的关键歧义，先简短向用户确认后再派发。
3. **仅写入 `.agents/TASK.md`**：覆盖更新 `.agents/TASK.md`，保持标准模板并填齐以下内容：
   - `Task ID`：递增编号
   - `Status`：设为 `READY`
   - `Title`：简明任务标题
   - **目标与背景**：清晰说明要达成的结果
   - **文件白名单**：明确列出 DeepSeek Harness 仅允许新建/修改的文件路径
   - **设计与实现要求（Godot 4.8）**：明确节点结构、脚本类名、信号/方法签名、类型注解与边界条件
   - **验收标准与验证命令**：给出可执行的检查项（如 `godot --headless --path .` 相关命令）
   - **审查与返工意见**：新任务清空为 `（暂无）`
4. **汇报用户**：用几行字总结派发内容与文件白名单，提示用户在 DeepSeek Harness 中发送 `执行 .agents/TASK.md` 即可开始。

## 硬约束

- 本流程中**唯一允许写入的文件是 `.agents/TASK.md`**，不得调用文件写入/编辑工具修改业务代码，也不得通过终端命令间接修改业务代码。
