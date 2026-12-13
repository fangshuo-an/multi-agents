# REPORT

> 本文件仅由 **Executor（DeepSeek Harness）** 写入，**Architect（规划与验收 Agent）** 读取验收。

- **Task ID**: `T-001`
- **Status**: `COMPLETED` <!-- COMPLETED | BLOCKED | IDLE -->

## 1. 变更文件清单

- 新建：
  - `project.godot` — Godot 4.8 工程配置（`config_version=5`、`Forward Plus`、默认主场景）
  - `scripts/01_lifecycle/lifecycle_probe.gd` — `class_name LifecycleProbe`（`extends Node`）生命周期探针
  - `scripts/01_lifecycle/lifecycle_demo.gd` — `class_name LifecycleDemo`（`extends Node3D`）教学场景主脚本
  - `scenes/01_lifecycle/lifecycle_demo.tscn` — `format=3` 场景：`LifecycleDemo` → `ParentProbe`/`ChildProbe` + `HudLayer/StatusLabel`
  - `tests/verify_lifecycle.gd` — `extends SceneTree` 的 Headless 断言脚本
- 修改：无
- 删除：无
- 引擎自动生成（非我方编辑，见第 4 节）：`scripts/01_lifecycle/lifecycle_probe.gd.uid`、`scripts/01_lifecycle/lifecycle_demo.gd.uid`、`tests/verify_lifecycle.gd.uid`、`.godot/`（已在 `.gitignore` 中）

> 白名单外文件零改动：`.agents/TASK.md`、`.agents/HISTORY.md`、`AGENTS.md`、`.gitignore` 均未触碰（`git status` 中 `M .agents/TASK.md` 为 Architect 派单时所写，不是本次执行改动）。

## 2. 实现摘要与关键说明

### project.godot
- `[application]`：`config/name="Godot 4.8 Learn"`、`run/main_scene="res://scenes/01_lifecycle/lifecycle_demo.tscn"`、`config/features=PackedStringArray("4.8", "Forward Plus")`。
- `[rendering]`：`renderer/rendering_method="forward_plus"`（为阶段 3 的 `LightmapGI` 烘焙预留）。

### lifecycle_probe.gd
- 全程静态强类型（变量、`_record` 参数、回调返回值），中文注释并对照 C / Rust（`_init`≈构造函数、节点树≈所有权层级、`queue_free()`≈帧末 `drop()`、`signal`≈类型化回调）。
- `static var event_log: Array[String] = []` + `static func clear_event_log()`，用于记录「连接信号之前」的启动期事件并供测试断言。
- `signal lifecycle_event(node_label: String, phase: String, detail: String)`；`_record()` 严格按要求写日志、`print("[Lifecycle][label] phase | detail")`、`emit` 三者一致。
- `_init` / `_enter_tree` / `_ready` / `_process` / `_physics_process` / `_exit_tree` 全部按卡实现；`_process` 与 `_physics_process` 各自受 `@export var log_tick_limit: int = 2` 限制，仅记录前 2 次。
- `_init` 注释明确说明 `.tscn` 的 `@export` 属性赋值发生在 `_init()` 之后、`_enter_tree()` 之前（因此启动日志首行显示默认标签 `Probe`）。

### lifecycle_demo.gd
- `@onready` 引用 `$ParentProbe`、`$ParentProbe/ChildProbe`、`$HudLayer/StatusLabel`。
- `_ready()` 连接两个探针的 `lifecycle_event`，并注释说明静态子节点早于父节点 `_ready()`，启动期日志只能从 `LifecycleProbe.event_log` 观察；随后 `_refresh_hud()` 并打印交互提示。
- `_unhandled_input()` 仅处理 `InputEventKey` 且 `pressed and not echo`：`Space` 生成、`Backspace` 释放、`R` 打印树、`Esc` 退出。
- `spawn_dynamic_probe()` 在 `add_child()` **之前**连接信号（注释说明其必要性），挂到 `ParentProbe` 下并推入 `_dynamic_probes`；`despawn_last_dynamic_probe()` 先清理尾部失效引用，再 `pop_back()` + `queue_free()`。
- `dump_tree_summary()` 用私有递归辅助 `_collect_tree_lines()` 生成缩进「节点名 (类型)」文本，`print()` 后返回。
- `_refresh_hud()` 输出中文指引（四个快捷键）、动态探针数量、已接收信号总数、最近一条事件。

### lifecycle_demo.tscn
- `format=3`、`load_steps=3`、两个 `ext_resource` 脚本；节点树与卡完全一致，`ParentProbe` / `ChildProbe` 均设 `probe_label`，`StatusLabel` 的 `offset_*` 为 24 / 24 / 820 / 360。

### verify_lifecycle.gd
- `extends SceneTree`，`_initialize()` 中 `_run_tests.call_deferred()`；`_check()` 辅助在条件不成立时打印 `[FAIL] <原因>` 并 `quit(1)`，之后逐条 `return`，不会继续误判。
- 覆盖卡中 1–7 全部断言：入树自顶向下、就绪自底向上、2 帧后双探针 `_process`、动态探针 `_enter_tree` < `_ready`、计数 1→0、`queue_free()` 后 `not is_instance_valid(dyn)` 与 `_exit_tree` 事件、最后 `quit(0)`。
- 额外只加了「场景加入树成功」这一条前置保护（`is_inside_tree()`），属于断言链的必要前提，未扩大需求范围。

## 3. 自测记录

环境：Godot `4.8.stable.official.6b1d9928d`，项目根目录 `D:\code\godot\learn`，headless。

- 执行命令 1：`godot --headless --path . --import`
  - 结果：`EXIT=0`；`first_scan_filesystem` DONE；`update_scripts_classes` 注册 `LifecycleDemo`、`LifecycleProbe`；无报错。

- 执行命令 2–4：
  - `godot --headless --path . --check-only --script res://scripts/01_lifecycle/lifecycle_probe.gd` → `EXIT=0`
  - `godot --headless --path . --check-only --script res://scripts/01_lifecycle/lifecycle_demo.gd` → `EXIT=0`
  - `godot --headless --path . --check-only --script res://tests/verify_lifecycle.gd` → `EXIT=0`
  - 三者均无解析错误 / 警告输出。

- 执行命令 5：`godot --headless --path . --quit-after 3`
  - 结果：`EXIT=0`，关键日志（顺序与卡中契约一致）：
    ```
    [Lifecycle][Probe] _init | constructed in memory (before scene properties)
    [Lifecycle][Parent] _enter_tree | path=/root/LifecycleDemo/ParentProbe
    [Lifecycle][Child] _enter_tree | path=/root/LifecycleDemo/ParentProbe/ChildProbe
    [Lifecycle][Child] _ready | children=0
    [Lifecycle][Parent] _ready | children=1
    [Lifecycle][Parent] _process | tick=1 delta=0.0184
    [Lifecycle][Child] _physics_process | tick=1 delta=0.0167
    [Lifecycle][Child] _exit_tree | leaving SceneTree
    [Lifecycle][Parent] _exit_tree | leaving SceneTree
    ```

- 执行命令 6：`godot --headless --path . --script res://tests/verify_lifecycle.gd`
  - 结果：`EXIT=0`，关键日志：
    ```
    [Lifecycle][Dynamic_1] _enter_tree | path=/root/LifecycleDemo/ParentProbe/Dynamic_1
    [Lifecycle][Dynamic_1] _ready | children=0
    [Lifecycle][Dynamic_1] _exit_tree | leaving SceneTree
    [PASS] T-001 lifecycle verification succeeded
    ```
  - 无 `[FAIL]`、无 `SCRIPT ERROR`、无 orphan / leaked instance 警告。

## 4. 阻塞项 / 需 Architect 确认的问题

无阻塞项。以下两点供验收时知悉，均未擅自处理：

1. **`.uid` 附属文件**：Godot 4.4+ 在执行 `--import` 时会为每个 `.gd` 生成 `<脚本>.gd.uid`（本次 3 个），属于引擎自动产物、无法在不破坏导入的前提下手工编辑。当前 `.gitignore` 未覆盖 `*.uid`，`git status` 会把它们显示为未跟踪文件。是否需要将它们纳入提交、或由 Architect 在 `.gitignore` 中增补规则，请拍板；我未修改 `.gitignore`（白名单外）。
2. **启动日志首行标签为 `Probe`**：这是 `@export` 属性在 `_init()` 之后才赋值的必然结果，已在 `lifecycle_probe.gd` 的 `_init()` 注释中按卡说明，非缺陷。
