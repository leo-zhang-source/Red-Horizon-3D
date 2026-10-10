# 阶段6 v01 实际参数表

来源：`data/logic_r7.json` 中逻辑检查运行时读出的脚本默认值（即本次验证所用的数值）。这些是调试起点，手感尚未经用户试玩确认。修改位置见 `mac_run_guide.md`。

## 场景根节点 FrontalCombatTest

| 参数 | 含义 | 值 |
| --- | --- | --- |
| `arena` | 战场（整机外廓必须在内） | `AABB(-20, 3, -12, 40, 22, 26)` |
| `spawn` | 出生点（机体原点） | `Vector3(0, 9, -2)` |
| `ridge` | 石脊（可撞地形） | `AABB(9, 0, -16, 5, 7, 34)` |
| `pillars` | 石柱（挡炮口/挡弹） | `Array[AABB]([AABB(9, 0, 50, 3, 16, 3), AABB(-12, 0, 50, 3, 16, 3)])` |
| `enemy_home` | 靶舰基准位置 | `Vector3(0, 13, 70)` |
| `wall_form_z` | 弹墙成形深度 z | `44.0` |
| `wall_speed` | 弹墙速度 m/s | `13.0` |
| `wall_telegraph` | 弹墙成形预警 s | `0.8` |
| `wall_interval` | 弹墙间隔 s | `4.2` |
| `wall_interval_late` | 靶舰半血后间隔 s | `3.4` |
| `first_wall_delay` | 开局首道弹墙延迟 s | `1.5` |
| `round_radius` | 敌弹半径 m（显示=判定） | `0.8` |
| `wall_spacing` | 弹墙六角间距 m | `2.2` |
| `gap_size` | 缺口安全区 宽×高 m | `Vector2(5, 4)` |

## 玩家 Player

| 参数 | 含义 | 值 |
| --- | --- | --- |
| `lateral_speed` | 左右速度 m/s | `14.0` |
| `vertical_speed` | 升降速度 m/s | `10.0` |
| `depth_speed` | 前后速度 m/s | `8.0` |
| `acceleration` | 加速度 m/s² | `60.0` |
| `deceleration` | 刹车减速度 m/s² | `90.0` |
| `dash_distance` | 冲刺距离 m | `9.0` |
| `dash_duration` | 冲刺时长 s | `0.22` |
| `dash_invuln_start` | 无敌开始 s | `0.03` |
| `dash_invuln_end` | 无敌结束 s | `0.19` |
| `dash_recharge` | 冲刺充能恢复 s | `2.0` |
| `max_hp` | 血量 | `5` |
| `hurt_protection` | 受伤保护 s | `0.6` |
| `core_offset` | 受击核心位置（机体坐标） | `Vector3(0, 2, 0.5)` |
| `core_radius` | 受击核心半径 m | `0.55` |
| `bank_degrees` | 横移侧倾（仅视觉）° | `22.0` |
| `pitch_degrees` | 升降俯仰（仅视觉）° | `7.0` |
| `attitude_response` | 姿态平滑 | `8.0` |

## 镜头 CombatCamera

| 参数 | 含义 | 值 |
| --- | --- | --- |
| `back_distance` | 后退距离 m | `26.0` |
| `height` | 高度 m | `10.0` |
| `look_ahead` | 前视距离 m | `40.0` |
| `look_height` | 前视点高度 m | `1.0` |
| `follow_fraction` | 跟随比例（左右, 上下, 前后） | `Vector3(0.35, 0.5, 0.85)` |
| `follow_response` | 跟随平滑 | `5.0` |
| `combat_fov` | FOV（垂直）° | `65.0` |

## 主炮 Gun

| 参数 | 含义 | 值 |
| --- | --- | --- |
| `fire_rate` | 射速 发/s | `12.0` |
| `round_speed` | 弹速 m/s | `220.0` |
| `round_range` | 射程 m | `160.0` |
| `round_radius` | 炮弹半径 m | `0.12` |
| `hit_tolerance` | 命中容错 m | `0.5` |
| `damage` | 每发伤害 | `1` |
| `fire_arc_degrees` | 射界半角 ° | `28.0` |
| `assist_pixels` | 辅助选中半径 px@720p | `60.0` |
| `assist_release_pixels` | 辅助释放半径 px@720p | `95.0` |
| `capacity` | 己弹上限 | `256` |

## 靶舰 Enemy

| 参数 | 含义 | 值 |
| --- | --- | --- |
| `max_hp` | 血量 | `600` |
| `sweep_amplitude` | 横移幅度 m | `10.0` |
| `sweep_period` | 横移周期 s | `9.0` |
| `auto_static_time` | 自动模式静止时长 s | `14.0` |
| `altitude_offset` | 高度跟随偏移 m | `3.0` |
| `altitude_min` | 最低高度 m | `8.0` |
| `altitude_max` | 最高高度 m | `24.0` |
| `altitude_response` | 高度跟随平滑 | `0.8` |

## 敌弹 EnemyRounds

| 参数 | 含义 | 值 |
| --- | --- | --- |
| `capacity` | 敌弹上限 | `1024` |
| `kill_z` | 回收深度 z | `-45.0` |
| `max_life` | 最长寿命 s | `14.0` |
| `grow_time` | 出现时长大 s | `0.35` |
| `trail_length` | 拖尾长度 m | `2.6` |
| `spent_fade` | 越过核心后淡出 s | `0.3` |

## 机体

ARES-07 外廓（机体坐标，+Z 向前）：`AABB(-5.3903, 0, -5.3, 10.7806, 4.6454, 11.5)`，取自 v11 GLB 实测（probe r2）。
