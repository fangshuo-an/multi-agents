# TASK

> 本文件仅由 **Architect（规划与验收 Agent）** 写入，**Executor（DeepSeek Harness）** 只读。

- **Task ID**: `T-001`
- **Status**: `DONE` <!-- READY | NEEDS_FIX | DONE | IDLE -->
- **Title**: 初始化 Godot 4.8 工程与阶段 1：基础 GDScript 及节点生命周期实验场景

## 1. 目标与背景

本仓库面向具有 **C / Rust 编程基础**的 Godot 初学者，采用「4 阶段范例驱动」路线学习 **Godot 4.8 节点生命周期、3D 摄像机、LightmapGI 烘焙与基础 GDScript**。

本任务为 **阶段 1（`T-001`）**：
1. 初始化标准 Godot 4.8 工程配置（采用 `Forward Plus` 渲染后端，为后续阶段 3 的 `LightmapGI` 烘焙打好基础）。
2. 构建「基础 GDScript 与节点生命周期」可交互教学场景：直观展示强类型 GDScript、`@export` / `@onready` / `signal`、父子节点 `_init` → `_enter_tree`（自顶向下）→ `_ready`（自底向上）→ `_process` / `_physics_process` → `_unhandled_input` → `_exit_tree` / `queue_free()` 的完整时序，并支持运行时动态生成与释放子节点。
3. 提供可运行的 Headless 自动化验证脚本，用断言证明上述生命周期顺序与内存释放语义正确无误。

## 2. 文件白名单（仅允许新建/修改以下路径）

- `project.godot`
- `scripts/01_lifecycle/lifecycle_probe.gd`
- `scripts/01_lifecycle/lifecycle_demo.gd`
- `scenes/01_lifecycle/lifecycle_demo.tscn`
- `tests/verify_lifecycle.gd`

> 严格遵守白名单：不得修改 `.agents/TASK.md`、`.agents/HISTORY.md` 或白名单外的任何文件；`.godot/` 为 Godot 导入生成的缓存目录，不在提交范围内。

## 3. 设计与实现要求（Godot 4.8）

### 3.1 `project.godot`
- 使用 Godot 4 标准的 `config_version=5`。
- `[application]`：
  - `config/name="Godot 4.8 Learn"`
  - `run/main_scene="res://scenes/01_lifecycle/lifecycle_demo.tscn"`
  - `config/features=PackedStringArray("4.8", "Forward Plus")`
- `[rendering]`：
  - `renderer/rendering_method="forward_plus"`

### 3.2 `scripts/01_lifecycle/lifecycle_probe.gd`
- 声明：`class_name LifecycleProbe`、`extends Node`。
- **代码风格**：全程使用静态强类型注解（变量、函数参数、返回值显式标注），并在关键回调处编写简明中文注释，适当对照 C/Rust 概念（例如：`_init` 类似构造函数、节点树类似所有权层级、`queue_free()` 类似延迟到帧末的 `drop()`、`signal` 类似类型化回调）。
- **静态事件日志**（用于记录连接信号前的启动期事件与供测试断言）：
  - `static var event_log: Array[String] = []`
  - `static func clear_event_log() -> void`
- **导出属性**：
  - `@export var probe_label: String = "Probe"`
  - `@export var log_tick_limit: int = 2`（`_process` 与 `_physics_process` 各自只记录和打印前 `log_tick_limit` 次，避免日志刷屏）
- **信号**：
  - `signal lifecycle_event(node_label: String, phase: String, detail: String)`
- **内部状态**：
  - `var _process_ticks: int = 0`
  - `var _physics_ticks: int = 0`
- **生命周期回调实现**：
  - 统一辅助方法 `_record(phase: String, detail: String = "") -> void`：
    - 将 `"%s:%s" % [probe_label, phase]` 追加到 `event_log`
    - `print("[Lifecycle][%s] %s%s" % [probe_label, phase, (" | " + detail) if detail != "" else ""])`
    - 触发 `lifecycle_event.emit(probe_label, phase, detail)`
  - `_init() -> void`：调用 `_record("_init", "constructed in memory (before scene properties)")`，并在注释中说明 `.tscn` 中配置的 `@export` 属性是在 `_init()` 之后、`_enter_tree()` 之前赋值的。
  - `_enter_tree() -> void`：调用 `_record("_enter_tree", "path=%s" % str(get_path()))`。
  - `_ready() -> void`：调用 `_record("_ready", "children=%d" % get_child_count())`。
  - `_process(delta: float) -> void`：若 `_process_ticks < log_tick_limit`，递增计数并调用 `_record("_process", "tick=%d delta=%.4f" % [_process_ticks, delta])`。
  - `_physics_process(delta: float) -> void`：若 `_physics_ticks < log_tick_limit`，递增计数并调用 `_record("_physics_process", "tick=%d delta=%.4f" % [_physics_ticks, delta])`。
  - `_exit_tree() -> void`：调用 `_record("_exit_tree", "leaving SceneTree")`。

### 3.3 `scripts/01_lifecycle/lifecycle_demo.gd`
- 声明：`class_name LifecycleDemo`、`extends Node3D`。
- `@onready` 引用子节点：
  - `@onready var parent_probe: LifecycleProbe = $ParentProbe`
  - `@onready var child_probe: LifecycleProbe = $ParentProbe/ChildProbe`
  - `@onready var status_label: Label = $HudLayer/StatusLabel`
- 成员变量：
  - `var _dynamic_probes: Array[LifecycleProbe] = []`
  - `var _spawn_counter: int = 0`
  - `var _signal_count: int = 0`
  - `var _last_event_text: String = "（启动完成，等待交互）"`
- 生命周期与交互：
  - `_ready() -> void`：
    - 连接 `parent_probe.lifecycle_event` 与 `child_probe.lifecycle_event` 到 `_on_lifecycle_event`（注释说明：静态子节点在父节点 `_ready()` 之前已完成自身的 `_enter_tree` 与 `_ready`，因此启动期日志需从 `LifecycleProbe.event_log` 观察）。
    - 调用 `_refresh_hud()` 并打印一行交互快捷键提示。
  - `_unhandled_input(event: InputEvent) -> void`：
    - 仅处理 `event is InputEventKey` 且 `event.pressed and not event.echo`：
      - `KEY_SPACE`：`spawn_dynamic_probe()`
      - `KEY_BACKSPACE`：`despawn_last_dynamic_probe()`
      - `KEY_R`：`dump_tree_summary()`
      - `KEY_ESCAPE`：`get_tree().quit()`
- 公共方法（供交互和自动化测试调用）：
  - `spawn_dynamic_probe() -> LifecycleProbe`：
    - `_spawn_counter += 1`
    - 创建 `var probe: LifecycleProbe = LifecycleProbe.new()`
    - 设置 `probe.name = "Dynamic_%d" % _spawn_counter`、`probe.probe_label = "Dynamic_%d" % _spawn_counter`
    - 在 `add_child()` **之前**连接 `probe.lifecycle_event.connect(_on_lifecycle_event)`（注释说明这样才能捕获动态节点入树时的 `_enter_tree` 和 `_ready` 信号）
    - 调用 `parent_probe.add_child(probe)`，推入 `_dynamic_probes`，刷新 HUD 并返回 `probe`。
  - `despawn_last_dynamic_probe() -> bool`：
    - 清理 `_dynamic_probes` 尾部无效引用；若仍非空，弹出最后一个节点 `var target: LifecycleProbe = _dynamic_probes.pop_back()`，调用 `target.queue_free()`，刷新 HUD 并返回 `true`；否则返回 `false`。
  - `get_dynamic_probe_count() -> int`：统计并返回 `_dynamic_probes` 中 `is_instance_valid(p)` 的数量。
  - `dump_tree_summary() -> String`：递归遍历当前子树生成缩进结构字符串，`print()` 后返回该字符串。
- 信号处理与 HUD：
  - `_on_lifecycle_event(node_label: String, phase: String, detail: String) -> void`：递增 `_signal_count`，更新 `_last_event_text` 并调用 `_refresh_hud()`。
  - `_refresh_hud() -> void`：在 `status_label.text` 显示中文教学指引（快捷键：`[Space]` 动态新增探针、`[Backspace]` `queue_free()` 释放最新动态探针、`[R]` 打印节点树、`[Esc]` 退出）以及当前动态探针数量、已接收信号总数、最近一条事件。

### 3.4 `scenes/01_lifecycle/lifecycle_demo.tscn`
- 使用标准 Godot 4.8 `.tscn` 文本格式（`format=3`）。
- 节点树结构：
  - `LifecycleDemo` (`Node3D`，挂载 `res://scripts/01_lifecycle/lifecycle_demo.gd`)
    - `ParentProbe` (`Node`，挂载 `res://scripts/01_lifecycle/lifecycle_probe.gd`，属性 `probe_label = "Parent"`)
      - `ChildProbe` (`Node`，挂载 `res://scripts/01_lifecycle/lifecycle_probe.gd`，属性 `probe_label = "Child"`)
    - `HudLayer` (`CanvasLayer`)
      - `StatusLabel` (`Label`，设置合理显示区域如 `offset_left = 24.0`, `offset_top = 24.0`, `offset_right = 820.0`, `offset_bottom = 360.0`)

### 3.5 `tests/verify_lifecycle.gd`
- `extends SceneTree`。
- 在 `_initialize() -> void` 中通过 `_run_tests.call_deferred()` 启动异步验收逻辑，避免阻塞树初始化。
- 依次断言以下条件（任一失败打印 `[FAIL] <原因>` 并 `quit(1)`，全部通过打印 `[PASS] T-001 lifecycle verification succeeded` 并 `quit(0)`）：
  1. 调用 `LifecycleProbe.clear_event_log()`，加载 `res://scenes/01_lifecycle/lifecycle_demo.tscn` 并实例化为 `LifecycleDemo`，加入 `root.add_child(demo)`。
  2. 校验入树顺序（自顶向下）：`event_log.find("Parent:_enter_tree")` 存在且 `< event_log.find("Child:_enter_tree")`。
  3. 校验就绪顺序（自底向上）：`event_log.find("Child:_ready")` 存在且 `< event_log.find("Parent:_ready")`。
  4. 等待 2 帧（`await process_frame` 两次），校验 `event_log` 中包含 `"Parent:_process"` 与 `"Child:_process"`。
  5. 调用 `var dyn: LifecycleProbe = demo.spawn_dynamic_probe()`，校验 `dyn != null`、`is_instance_valid(dyn)`、`demo.get_dynamic_probe_count() == 1`，且 `event_log.find("Dynamic_1:_enter_tree")` 存在并 `< event_log.find("Dynamic_1:_ready")`。
  6. 调用 `var ok: bool = demo.despawn_last_dynamic_probe()`，校验 `ok == true`；等待 2 帧（`await process_frame` 两次），校验 `not is_instance_valid(dyn)`、`demo.get_dynamic_probe_count() == 0` 且 `event_log.has("Dynamic_1:_exit_tree")`。
  7. 调用 `demo.queue_free()` 并 `await process_frame`，确保无残留错误后 `quit(0)`。

## 4. 验收标准与验证命令

在项目根目录（Windows PowerShell 5.1）依次执行以下命令，所有命令退出码均需为 `0`，无 GDScript 解析/运行报错：

```powershell
godot --headless --path . --import
godot --headless --path . --check-only --script res://scripts/01_lifecycle/lifecycle_probe.gd
godot --headless --path . --check-only --script res://scripts/01_lifecycle/lifecycle_demo.gd
godot --headless --path . --check-only --script res://tests/verify_lifecycle.gd
godot --headless --path . --quit-after 3
godot --headless --path . --script res://tests/verify_lifecycle.gd
```

预期结果：
1. `--import` 正常生成 `.godot/` 缓存并退出。
2. 三个脚本的 `--check-only` 静态检查全部通过，无错误。
3. `--quit-after 3` 可正常启动默认主场景 `lifecycle_demo.tscn` 并打印 `Parent` / `Child` 生命周期日志后退出。
4. `verify_lifecycle.gd` 输出 `[PASS] T-001 lifecycle verification succeeded` 并以退出码 `0` 结束。

## 5. 审查与返工意见（仅 `Status: NEEDS_FIX` 时填写）

（暂无）
