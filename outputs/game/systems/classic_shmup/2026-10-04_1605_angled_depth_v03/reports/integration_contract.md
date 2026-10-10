# 正式场景对接准备 v1（实现 v03）

本文件是未来接入约定。本轮已经实现并检查入口接口、上下文复制、结束结果、暂停、返回请求和场景退出清理；没有修改 F5、登机信号、巡航流程或正式进度存档。

## 入口

场景：`res://场景/传统弹幕测试/classic_shmup_test.tscn`。

根节点脚本提供：

| 接口 | 作用 |
|---|---|
| `begin_encounter(options: Dictionary = {})` | 重新准备并开始；可在加入场景树之前调用，加入后开始 |
| `set_encounter_paused(value: bool)` | 只暂停这一场战斗，不更改 `SceneTree.paused` |
| `restart_encounter()` | 结束当前局并回准备画面；战斗中重开先发出一次 aborted 结果 |
| `get_encounter_result()` | 返回结束结果的深复制；战斗未结束时为空 |
| `request_return()` | 请求上层返回；战斗中调用会先以 aborted 结束 |
| `encounter_started(context)` | 实际开始时通知上层 |
| `encounter_finished(result)` | 每局只发一次 victory / defeat / aborted |
| `return_requested(result)` | 同一次返回请求只通知一次，上层决定去哪里 |

`embedded=true` 时返回请求不自行切换场景；独立 F6 模式返回准备画面。运行中直接按 R 可能发出 aborted，正式任务处理器必须区分中止和击败，不能当成通关。

## v03 无敌测试补充

独立 F6 默认 `test_invincible=true`；`embedded=true` 正式嵌入时默认 false。上下文可显式传入 `test_invincible`；无敌强制 diagnostic，本局不计正式最高分。结束结果与性能记录新增 `test_invincible` 字段。

## 输入上下文

只支持以下字段：

- `mission_id`：字符串任务标识；默认 standalone。
- `seed`：整数种子；默认 713，可重现敌人选择和散射。
- `last_wave`：1–3；默认 3。少于 3 自动标记为练习局。
- `diagnostic`：布尔值；默认 false；局中标记后本局持续保留，不写正式最高分。

上下文深复制，不保存调用者的可变字典引用。当前每局按五格护盾加一次核心保命开始；未实现从巡航带入受损血量、装备、任务奖励、货币或航路。这些属于未来正式对接时需要另行确定的规则，不能因有接口就自动发奖励。

## 结束结果

结果包含 `schema_version=1`、`mode=classic_shmup`、`version=v03`、`mission_id`、`session_id`、`outcome`、`wave`、`kill_score`、`time_bonus`、`score`、`elapsed_seconds`、`rank`、`perfect`、`remaining_health`、`diagnostic` 和 `seed`。`get_encounter_result()` 与信号结果均为复制。

通关总分沿用击破分加时间分：`击破分 + round((145 - 用时秒数) × 20)`。本版全击破分 14300：小兵 1000、精英 1500、四炮台 800、核心 1000、船体 10000。采用旧场景覆盖值，不使用母舰脚本中被覆盖的炮台分和船体血量。

直接释放节点会记录中止性能信息，但不要依赖节点销毁阶段发任务结果。正式上层应先调用 `request_return()` 或 `restart_encounter()`，收到结果后再释放。

## 未来上层该负责的事

1. 保存巡航/任务状态，停用巡航的输入与相机，然后进入独立战斗场景。推荐场景阶段切换；如必须并存，使用独立 World3D 的 SubViewport 并明确输入路由。不要把两个都在处理 WASD、带 Camera3D/WorldEnvironment 的场景直接叠在同一世界。
2. 设置 `embedded=true`，连接开始、结束和返回信号，再加入场景树。返回处理建议使用延迟连接或 `queue_free()`，避免在信号回调里立即释放仍在处理输入的对象。
3. 调用 `begin_encounter`。只有 active 战斗接受移动和翻滚。失去窗口焦点会本地暂停，需要明确继续。
4. 按 `session_id` 去重结果；仅接受非 diagnostic 的 victory 作为未来任务成功候选。这个模式当前不会推进正式任务。
5. 收到返回请求后移除战斗场景，恢复正确的巡航位置、相机、控制与灯光。

示例仅用于未来主流程的控制脚本，本轮未加入机库：

```gdscript
var combat = preload("res://场景/传统弹幕测试/classic_shmup_test.tscn").instantiate()
combat.embedded = true
combat.encounter_finished.connect(_on_combat_finished, CONNECT_DEFERRED)
combat.return_requested.connect(_on_combat_return, CONNECT_DEFERRED)
# 调用方先完成世界、相机和输入切换，再挂载。
combat.begin_encounter({"mission_id": "mission_01", "seed": 713})
add_child(combat)
```

## 已检查和待检查

已检查：树外开始请求、正式飞机实例化、上下文/结果复制、结果单次发出、局部暂停、返回幂等、清理输入和音频总线；退出新模式后旧 F6 与 F5 均能在隔离副本中实例化。

尚未接入与验证：实际巡航转战斗/战斗返航、存档断点恢复、正式奖励、手柄、玩家手感和图形表现。现有机库效果与自然操作仍需用户按 F5 复验，哈希不变及无图形加载不等于完整体验通过。
