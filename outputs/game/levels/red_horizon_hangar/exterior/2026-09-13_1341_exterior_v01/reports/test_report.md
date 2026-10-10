# 07 号机库外观 v01 · 测试报告

- 环境：Godot 4.6.3，Apple M4，Metal Forward+，中画质档。
- 测试都在工程的临时副本里跑，副本的 `config/name` 改过名，不会写到正式的 `user://` 日志。
  - `rh3d_ext_impl`：主副本，先拍改前、再打补丁拍改后，并跑回归。
  - `rh3d_ext_check`：正式工程加补丁，用来验证字体修复。
  - `rh3d_ext_ab`：主副本去掉外观节点，做 A/B。
- 截图：窗口 3420×2146，改前 `before_impl`、改后 `after2_impl` 在同一副本、同一窗口里拍。验证和回归脚本都用 headless 运行。
- 所有命令都经 `project_journal.py` 留档，日志在 `logs/`，数据在 `data/`。

## 1. 外观自身（`scripts/validate_exterior.gd`）

| 轮次 | 结果 |
|---|---|
| r1（`logs/validate_exterior_r1.log`） | 29 项全过，但日志有 2 行 `Triangulation failed`：DIN Condensed 的大写 N，见 §5 |
| r2（`logs/validate_exterior_r2.log`，`data/check_r2/exterior_validation.json`） | 29 项全过，0 行三角化错误 |

r2 的主要结果：

- **9 条射线都先打到新外壳**：
  - 屋脊 y 22.22
  - 屋顶篷布 y 17.24
  - 前山墙 z 30.61
  - 门头 z 31.75
  - 东侧车间 x 26.5
  - 西侧气闸 x −22.4
  - 脚手架 x −21.05
  - 灯杆 z 27.2
  - 西墙墙脚 x −18.8
- **出库通道**：x ±6、y 0.25–6.9、z 24–70 这个盒子和外观碰撞体接触 0 次。
- **飞机被新屋顶挡住**：飞机大小的盒子（10.8 × 4.65 × 11.5 m）在 19 m 高处（高于旧平顶 15.24 m）朝机库飞，中心停在 z 37.62，挡住它的是外观碰撞体。
- **地面玩家被新墙挡住**：胶囊体从外面走向西墙，中心停在 x −19.14，墙脚表面在 x −18.8。
- **灯**：4 盏射灯，都不投影，不受画质档的阴影开关管理。
- **显隐规则**：
  - 室内 3 个位置（地面、平台、破口旁）都只显示门口部分，修补也隐藏；
  - 室外全部显示；
  - 旧屋顶之上、新拱顶之内算室外；
  - 打开 `repair_visible_inside` 后，室内能看到修补。
- **规模**：约 50 ms 生成；三角面为门口部分 12,668、仅室外 13,574、修补 5,664；30 个表面；碰撞 8,454 个三角形。窗口运行时生成时间是 148 ms。

## 2. 室内逐像素对比（`data/compare_before_impl_vs_after2_impl.json`）

| 机位 | 明显变化（>10/255） | 很大变化（>30/255） | 说明 |
|---|---:|---:|---|
| 仰视屋顶 | 0.000% | 0.000% | 绘制调用 898 → 898 |
| 地面看破口 | 0.000% | 0.000% | 绘制调用 246 → 246 |
| 破口下仰视 | 0.000% | 0.000% | 绘制调用 106 → 106 |
| 高处总览 | 0.896% | 0.385% | 只在门洞里 |
| 登机平台 | 1.260% | 0.714% | 只在门洞里 |
| 登机镜头 | 1.468% | 0.705% | 只在门洞里 |
| 门口平视门外 | 6.287% | 4.613% | 门外的停机坪、边灯、灯杆 |
| 门外往外看 | 45.902% | 42.506% | 机位本身在门外 |

热力图在 `renders/comparison/diff_i*_before_impl_vs_after2_impl.png`。计划批次在 3420×2146 和 1280×720 下各重拍过同一场景，逐像素差异都是 0.000%，所以上面的非零值都是真实变化。

## 3. 性能（同一副本、同一窗口）

- 室外 8 个机位：绘制调用每个都 +30，阴影绘制调用 +30 到 +111，图元 +31,906。
- 室内：看得到门的机位绘制调用 +9，看不到门的 +0；阴影绘制调用 +0 到 +36。
- 帧时间：改后比改前 −7.39 到 +0.56 ms，都在同机重拍的波动范围内，没有看出系统性增加。
- 计划阶段的草模有 65 个未合并的道具节点，绘制调用 +50 到 +65；正式版按材质合并后是 +30。

## 4. 原有功能回归（带外观，`data/regress/`）

| 脚本 | 结果 |
|---|---|
| v10 `validate_ground_launch.gd`（步行、跳跃、平视登机） | 32/32 |
| v11 `regression_ground.gd` | 32/32 |
| v10 `validate_launch_input.gd` | 12/12 |
| v11 `validate_flight.gd`（自由飞行与追尾镜头，5071 个采样） | 373/373 |
| v11 `validate_flight_input.gd` | 10/10 |
| v10 `validate_launch.gd`（出库扫掠与镜头） | 357/358，见下 |

`validate_launch.gd` 唯一失败的一项是 `whole aircraft and camera end outside hangar`。

- 带外观时：飞机没有被挡（block_count 0），镜头 0 交叠、0 次扫掠碰撞，终点相机在门外（z 32.2，y 6.4）。
- A/B：同一副本去掉外观节点（tscn 恢复为 `1a715f08…`），结果完全相同，见 `data/ab_no_exterior/launch_validation.json` 和 `logs/ab_launch_no_exterior.log`。
- 原因：`launch_assist_3d.gd` 第 103–107 行出库时设 `EXIT_READY` 并发出 `hangar_cleared`，这个信号立即触发自由飞行的 `activate()`，状态改成 `FREE_FLIGHT`。v10 脚本仍要求最终状态为 `EXIT_READY`。
- 结论：这是阶段 5 之后需要更新的脚本期望，不是外观造成的。已记入 ERROR_LOG `20315d5a843f`，交给负责飞行的会话处理。

## 5. 发现的问题与处理

1. **字体丢字母**：DIN Condensed 的大写 N 在 TextMesh 里三角化失败，门头显示成 “RED HORIZO.”，西墙显示成 “RED HORIZO”。
   - `scripts/probe_fonts.gd` 逐个字体测试：DIN Condensed 和 DIN Alternate 写单词会失败；Avenir Next Condensed、Arial Narrow、Helvetica Neue 和默认字体都是 0 次。
   - 处理：数字仍用 DIN Condensed，文字改用 Avenir Next Condensed，曲线步长调粗。
   - 修复后 0 次错误（r2 和 `logs/capture_after2_impl.log`），截图里门头和西墙字母齐全。ERROR_LOG `c64a93d8c4a3`。修复前各回归日志里的同名 ERROR 都是这个原因，不影响流程和碰撞结果。
2. **v10 出库脚本的最终状态检查过时**：见 §4。
3. 截图全部为 0 次未绘制、0 个过期画面，都用了置顶窗口、`caffeinate -du` 和相机移动后的落帧计数。

## 6. 没有验证的内容

- 用户在编辑器里按 F5 的实际手感，以及长时间自由飞行时绕机库的观感。
- 其他分辨率、其他显卡和其他电脑的字体。
- 物理手柄。
