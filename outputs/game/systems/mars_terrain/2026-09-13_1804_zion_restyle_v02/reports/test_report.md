# 测试报告：火星地表 v02（Zion / Bryce 风格）

批次：`outputs/game/systems/mars_terrain/2026-09-13_1804_zion_restyle_v02/`
计划：`2026-09-13_1637_zion_restyle_plan_v01`（用户 2026-09-13 18:04 回复“按推荐执行”：R+ 配色、接受暗一档偏橙、砂岩只留层理细纹去掉裂缝）
环境：Apple M4、macOS、Godot 4.6.3 Forward+（Metal）。所有测试在工程副本 `temp/godot_copy/`（config/name 已改）里跑，副本的地表文件与正式工程逐个哈希一致（`data/copy_terrain_hashes.json`）。所有命令经 `tools/project_journal.py run`，日志在 `logs/`，失败日志保留。

## 1. 结果汇总

| 项 | 结果 | 证据 |
|---|---|---|
| 逐脚本 check-only（4 个地表脚本 + 3 个测试脚本） | 0 错误 | `logs/check_only_*_r1.log` |
| 单元检查（v01 脚本改写第 6 节） | 22 / 22 | `data/unit_r1.json` |
| 流式检查（v01 脚本原样） | 17 / 17 | `data/stream_r1.json` |
| 机库集成检查（v01 脚本原样） | 12 / 14，2 项失败与地形无关（§3.1） | `data/hangar_terrain_r1.json`、`data/ab_hangar_terrain_v01.json` |
| 飞行会话回归：ground / preflight / interruptions / launch / launch_input | 32 / 66 / 14 / 358 / 12 全过 | `data/flight_r1/*` |
| 自由飞行验证 validate_flight（v11） | 372 / 373，1 项与地形无关（§3.2） | `data/flight_r1/validate/`、A/B：`data/ab_flight_v01/validate/` |
| 飞行输入 validate_flight_input（v11） | 10 / 10 | `data/flight_r1/input/flight_input.json` |
| 距离开关检查 check_distance（v12） | 8 / 8 | `data/flight_r1/check_distance.json` |
| 实现 = 已批准原型（3 张 1 km 高度图逐位比较） | 全部逐位相同，最大差 0 m | `data/compare_r1.json` |
| 二维重复度 | v01 0.48–0.49 → v02 0.21–0.25 | `data/spectral_repetition_v02.json` |
| 机库室内（同一脚本、同一 3420×2146 窗口、机械臂冻结） | i4 / i7 / i8 为 0.000%；i2 1.2%、i5 1.1%，变化全在能看到室外的像素（§4） | `data/compare_r1.json`、`renders/comparison/diff_*_r1.png` |

## 2. 关键数据

- 地貌占比（400 km 范围随机 12,000 点）：土丘区 57.9%、砂岩区 42.1%、台地 29.0%；高于 60 m 的点 11.7%；高度范围 −63 … 166 m。
- 陨石坑：179 个 / 100 km²（v01 约 11,200）；深度系数全部 ≤ 0.12。
- 平地区偏差 3e-9 m；机库 150–400 m 内最大 |h| 37.7 m（盆地，< 60 m）；`height_at` 与网格顶点完全一致。
- 240 块远距离地块两两最小 RMS 1.34 m（v01 阈值 0.3 m）；262 km 剖面最大自相关 0.19（< 0.9）。
- 跨 LOD 最大缝隙 1.16 / 3.10 / 8.40 m，均小于对应裙边深度（5 / 8 / 14 m）。
- 每块 LOD0 碎石平均 25.7 个。
- 流式：初次加载 0.64 s；150 m/s 与 600 m/s 飞行 0 个空洞，镜头下 100% 是最细地块；主线程装入最多 2.98 ms；跳到 1000 km 后 349 ms 出现地面。
- 单线程耗时（单元检查中，5 次中位数）：LOD0 20.2 ms、LOD1 5.8 ms、LOD2 1.6 ms、LOD3 0.54 ms；`height_at` 12.6 µs。这一轮与 v01 不在同一进程，绝对值受当时机器负载影响；同进程 A/B 以计划批次 probe r4 为准（LOD0 8.24 → 12.65 ms、`height_at` 10.59 → 6.94 µs）。

## 3. 失败项归因

### 3.1 机库集成检查 2 项（与地形无关）

失败项：“former 11 m ridge 18 no longer blocks: ground at −0.2 m”“flat takeoff corridor in front of the door at −0.2 m”。射线在 (11.7, 53.5) 和 (0, 95) 都打在 y = 0.00。

原因：另一会话的机库外观 v01（`场景/机库外观/hangar_exterior.gd:847–849`）在门前新建了停机坪（x ±21 m，z 到 118 m，顶面 0，碰撞层 1），射线先打到停机坪。地形自身在这两点仍是 −0.2 m（`height_at` 与平地区检查通过，步行者站在走廊上 y = −0.1997）。

A/B：同一脚本在计划批次副本（v01 地形 + 同一外观）里跑，同样这 2 项失败，射线同样是 0.00（`logs/ab_hangar_terrain_v01_plan_copy.log`）。结论：v01 检查脚本写于外观接入之前，期望值过时，不是本批次造成的。

### 3.2 validate_flight 1 项（与地形无关）

失败项：“soft boundary turns aircraft before 800 m”。v12（`2026-09-13_1459_distance_limit_off_v12`）按用户要求把 `distance_boundary_enabled` 默认设为 false，关闭了 600 m 软返航和 800 m 硬挡停；v11 的这项检查仍按旧边界期望。A/B：同一脚本在计划批次副本（v01 地形）里跑，同样只失败这 1 项，373 项、5071 帧（`logs/ab_validate_flight_v01_plan_copy.log`）。其余 372 项（含地形高度保护、持续顶墙、下降、取景）全部通过。

## 4. 画面

截图：`capture_v02.gd` 在 v02 副本（`v02_r1`）和计划批次副本（v01 地形，`v01_r1`）里各跑一遍，24 个机位，0 次未绘制、0 张过期帧，窗口 3420×2146。

**室内**：天花板 i4、破口 i7、破口仰视 i8 逐像素不变。平台 i2 变化 1.2%，都在门洞那一横条（y 933–1144）；总览 i5 变化 1.1%，在门洞、右侧开口，以及墙顶一圈细缝里（外观批次记录过的 3–6 cm 板缝，从缝里看得到室外地形）。机库内部本身没有任何变化。

**与已批准原型比较**：19 个室外机位的地面平均色与计划批次 R+ 原型（`zion_r4Rp`，1280×720，缩放后比较）每通道相差 ≤ 0.011。像素差占比 1.6–21%，主要来自分辨率不同和原型截图时机械臂未冻结（门口机位）；砂岩近景 1.6%，对应删掉的裂缝。

**帧指标**（同一窗口，24 帧平均）：

| 机位 | v01 | v02 | 可见图元 v01 → v02 |
|---|---|---|---|
| 01 门口 | 8.40 ms | 8.23 ms | 0.17 → 0.20 M |
| 03 门外 | 7.20 ms | 7.16 ms | 0.13 → 0.16 M |
| 05 回望机库 | 8.03 ms | 7.64 ms | 0.49 → 0.48 M |
| 06 300 m 俯瞰 | 7.41 ms | 7.87 ms | 0.41 → 0.42 M |
| 13 低空 | 6.29 ms | 7.62 ms | 0.13 → 0.19 M |
| 14 高空 | 6.75 ms | 6.72 ms | 0.11 → 0.16 M |
| 16 侧向 700 m | 5.53 ms | 6.68 ms | 0.12 → 0.16 M |

机库附近 ±0.4 ms 内；野外低空两个机位 +1.1–1.3 ms（地形着色器更重、图元多约 45%），仍在 8 ms 以内。单次 24 帧平均，未做多次重复。

对比图：`previews/before_after_v02.jpg`。

## 5. 限制

- 本轮只在 M4 上测；更慢的机器上高速低飞时，LOD0 地块生成（后台）可能晚到。
- 贴地近看无碎石颗粒纹理；砂岩层理细纹 260 m 外淡出。
- 地面比参照照片暗一档、偏橙，这是用户已接受的灯光上限（计划批次 §7.2）。
