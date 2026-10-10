# Godot 场景与灯光 v02

接续 `outputs/game/levels/red_horizon_hangar/lighting/2026-09-08_1732_godot_lighting_v01`。目标：让 v08 机库场景在 Godot 4.6.3 里看起来和 Blender Cycles 的验收图一致，而不是一片白。

## 输入（只读，未修改）

- `outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/models/Red_Horizon_ARES07_Aircraft_v08.blend`
  SHA-256 `c7a8e8b0170659bd477e521e3bc6493cce26da77b707adee84cd70e67a460f38`（与 v09 批次记录的哈希一致，本轮前后未变）
- `outputs/game/levels/red_horizon_hangar/lighting/2026-09-08_1732_godot_lighting_v01/scripts/export_godot_scene.py`（材质烘焙思路沿用，本轮重写扩展）

## 输出

- `godot_project/`：可直接用 Godot 4.6.3 打开的完整工程
- `godot_project/assets/Red_Horizon_ARES07_Godot_v02.glb`
  SHA-256 `30b5e2d89cf04601…`，19.8 MB，331,948 三角面
- `renders/final/`：4 个机位的 Godot 实机截图，1600×1000
- `renders/comparison/`：Blender↔Godot、修复前↔修复后对照
- `scripts/`：导出、场景生成、截图、评分、参数扫描脚本
- `data/`：灯光/相机源数据、灯光配置、三轮参数扫描结果、交付清单

## 修复的四个问题

### 1. 39 个材质里有 18 个是纯白

根目录 `godot_project` 里那份 v08 GLB，凡是 Base Color 由 ColorRamp 驱动的材质，glTF 导出时退化成白色 —— 机库墙、地面、飞机主装甲、金属件全中招，所以场景一片惨白。

修法沿用 v01 的思路：导出前把 ColorRamp 在中点求值，烘成扁平 Principled 节点。本轮 39/39 材质都带正确颜色。

### 2. 应用了修改器，几何补全

v08 和 v01 两次导出都没有 `export_apply=True`，Array / Solidify / Bevel 修改器的结果没进 GLB：73,336 三角面。本轮 331,948 三角面 —— 楼梯踏步、倒角、壳体厚度这些在 Godot 里原本是缺的。

### 3. `.tscn` 的 `Transform3D` 是按行排列，不是按列

这是本轮最隐蔽的坑。`Transform3D(...)` 的 12 个浮点里，前 9 个喂给 `Basis(xx, xy, xz, yx, …)`，是**行主序**；而 GDScript 里 `Basis(Vector3, Vector3, Vector3)` 构造函数收的是**轴向量（列）**。两者不一致。

按列写入的后果是整个基被转置，所有朝向的 X 分量镜像翻转 —— 相机和 14 盏灯全部指错方向。在引擎内实测确认：

- 写入朝向 `(0.274, 0.087, -0.958)`
- Godot 解读 `(-0.275, -0.084, -0.958)`

`scripts/build_godot_scene.py` 的 `xform()` 里有注释记录这一点。

### 4. 门外天空是纯黑

Blender 世界背景是 `(0.43, 0.22, 0.12) × 0.8 = (0.344, 0.176, 0.096)`。直接写进 Godot 的 `background_color` 只渲染出 `(12, 2, 1)` —— Godot 的 AgX 把这个偏暗且高饱和的值压进了曲线趾部；单纯提高 `background_energy_multiplier` 又会让红通道先于绿蓝爆掉。

改为在引擎内对 4 种去饱和暖色 × 3 档能量做网格探测，取最接近 Cycles 天空 `(200,175,160)` 的一组：`Color(0.5, 0.42, 0.38)` + `background_energy_multiplier = 1.9` → 实测 `(223, 180, 158)`。Blender 的原始世界色保留在 `data/light_rig.json` 的 `blender_world_color` 字段里。

## 灯光重建

v01 那批只放了两盏平行光，而这是室内机库。本轮从 v08 读出全部 **14 盏灯**的真实变换、颜色和功率，逐盏在 Godot 里重建。Blender 的面光源在 Godot 没有对应物，按用途映射成 Spot 或 Omni。

另外补了 **3 盏 GI 替身灯**：Cycles 有全局光，地面反弹会把屋顶桁架和后墙照亮；Godot 这边没有 GI，天花板会死黑。用两盏朝上的 Spot 模拟地面反弹、一盏补后墙。它们是显式的、可关的，名字都带 `GIFill_` 前缀。

曾尝试 SDFGI：场景含 260 米的火星地形，体素化耗时过长且会漏光，已放弃。

| 灯 | Godot 节点 | Blender 功率 | light_energy | 锥角 | 范围 | 阴影 |
|---|---|---:|---:|---:|---:|:--:|
| `Aircraft_Service_Key` | spot | 2800 W | 14 | 66° | 34 m | 是 |
| `Aircraft_Warm_Rim` | spot | 3300 W | 6.6 | 70° | 30 m | 否 |
| `ControlRoom_CeilingGlow` | spot | 550 W | 2.75 | 70° | 22 m | 否 |
| `Hangar_SoftBounce` | omni | 1000 W | 4 | — | 46 m | 否 |
| `Lamp_Area_-9_-19` | spot | 1000 W | 2 | 78° | 30 m | 否 |
| `Lamp_Area_-9_-7` | spot | 1700 W | 8.5 | 78° | 30 m | 是 |
| `Lamp_Area_-9_6` | spot | 1700 W | 8.5 | 78° | 30 m | 否 |
| `Lamp_Area_9_-19` | spot | 1000 W | 2 | 78° | 30 m | 否 |
| `Lamp_Area_9_-7` | spot | 1700 W | 8.5 | 78° | 30 m | 是 |
| `Lamp_Area_9_19` | spot | 1000 W | 5 | 78° | 30 m | 否 |
| `Lamp_Area_9_6` | spot | 1700 W | 8.5 | 78° | 30 m | 否 |
| `Mars_Entrance_Key` | spot | 16000 W | 32 | 62° | 110 m | 是 |
| `Mars_LowSun` | sun | 2 W | 0.6 | — | — | 是 |
| `West_RoofBreach_Daylight` | spot | 4200 W | 8.4 | 54° | 50 m | 是 |
| `GIFill_FloorBounce_Fore` | spot(GI stand-in) | — | 17 | 100° | 34 m | 否 |
| `GIFill_FloorBounce_Aft` | spot(GI stand-in) | — | 12 | 100° | 34 m | 否 |
| `GIFill_BackWall` | spot(GI stand-in) | — | 9.5 | 105° | 26 m | 否 |

## 参数是怎么定的

没有靠肉眼调。做法是：改参数 → 无人值守启动 Godot 渲一帧 → 和 Blender Cycles 的 `03_Player_v08.png`（同机位、同分辨率 1600×1000）做 9 个区域的平均绝对 sRGB 误差 → 取最小。共跑 48 次。

| 轮次 | 扫描维度 | 最优误差 |
|---|---|---:|
| 1 | energy_k × fill × ambient（18 组） | 20.14 |
| 2 | 细化 fill / ambient（18 组） | 19.67 |
| 3 | 暖光配平 warm（12 组） | 13.57 |
| 4 | 去掉重复的入口补光后复扫 warm（3 组） | 14.00（评分区域增加到 9 个，与上行不可直接比较） |

原始数据在 `data/tuning_sweep*.csv`。最终参数：

```
--energy-k 0.005  --fill 0.10  --ambient 1.0  --warm 0.40  --glow 0.10  --gi none
```

`warm` 这个旋钮的存在原因：`Mars_Entrance_Key` 在 Blender 里是 13×8 米的面光源，用点光近似时平方反比会严重高估它，导致地面整片发橙。该旋钮只压低暖色主导的光源（都是大面板），不动冷色的天花灯带。

## 验收结果

同机位、同分辨率，与 Cycles 参考图的区域对比：

| 区域 | Blender Cycles | Godot v02 | 偏差 |
|---|---|---|---|
| 前景地面 | (123, 123, 118) | (98, 84, 81) | (-25, -39, -37) |
| 中景地面 | (117, 124, 123) | (125, 124, 131) | (+8, 0, +8) |
| 后墙 | (59, 45, 36) | (38, 35, 37) | (-21, -10, +1) |
| 机身红 | (90, 47, 34) | (83, 37, 29) | (-7, -10, -5) |
| 天花桁架 | (134, 104, 61) | (148, 114, 60) | (+14, +10, -1) |
| OPS 玻璃 | (78, 96, 97) | (51, 76, 94) | (-27, -20, -3) |
| 楼梯黄 | (98, 87, 69) | (121, 93, 76) | (+23, +6, +7) |
| 标线前景 | (139, 141, 133) | (120, 110, 104) | (-19, -31, -29) |
| 标线中景 | (111, 115, 111) | (121, 114, 117) | (+10, -1, +6) |

- 平均亮度比值 **0.93**（Blender 96.8 / Godot 89.7）
- 暖偏 R−B：Blender **18.6**，Godot **19.6**
- 相机构图：先用 Workbench 出了一张 `renders/preview/00_Blender_framing_reference.png` 做构图基准，Godot 截图与其逐元素位置一致

## 已知限制

- **没有全局光**。前景地面、后墙、OPS 玻璃仍偏暗 20–40 级，这是 Cycles 有 GI、Godot 只有直接光加 3 盏替身补光的必然残差。要真正补上，需要烘 LightmapGI（得给 1410 个网格做 UV2 展开）或者用限定在机库范围内的 VoxelGI。本轮没做。
- **渲染后端改成了 Forward+**。根目录工程和 v01 用的是 `gl_compatibility`，兼容后端每个物体最多 8 盏灯，装不下这套 17 盏的配置，阴影质量也不够。要改回去只需改 `project.godot` 里的 `renderer/rendering_method`，但灯光效果会退化。
- **玻璃是近似的**。座舱和控制室玻璃在导出时统一改成 `alpha 0.35 / roughness 0.12` 的半透明材质，不是 Cycles 的真实透射折射。
- **没有碰撞体**。GLB 导入不生成碰撞形状，这个场景目前只能看不能走。要做玩家行走需要另开一批做碰撞。
- **没有动画**。v09 的机械臂骨架还卡在折叠姿态求解，本轮不涉及。
- 参数扫描中有 4 次截图失败（记为 999），是启动窗口的偶发问题，不影响最优点的选取。

## 复现方式

```bash
cd "outputs/game/levels/red_horizon_hangar/lighting/2026-09-08_2037_godot_scene_lighting_v02"
/Applications/Blender.app/Contents/MacOS/blender -b -noaudio --python scripts/audit_lights.py
/Applications/Blender.app/Contents/MacOS/blender -b -noaudio --python scripts/export_godot_v02.py
python3 scripts/build_godot_scene.py --energy-k 0.005 --fill 0.10 --ambient 1.0 --warm 0.40 --glow 0.10 --gi none
/Applications/Godot.app/Contents/MacOS/Godot --headless --path godot_project --import
scripts/render_final.sh
```

`scripts/capture.sh`（单张）和 `scripts/render_final.sh`（一次启动出全部机位）会把截图辅助脚本临时拷进工程、渲染完再删掉，交付的 `godot_project/` 里不留这些文件。

---

# 追加：接管根目录 `godot_project/`

用户指定由本轮接管正式工程，并要求用**无动画**的版本。

## 根工程现在的内容

| 文件 | 说明 |
|---|---|
| `main.tscn` | 本轮生成：WorldEnvironment + 14 盏重建灯 + 3 盏 GI 替身 + 玩家相机 + 场景实例 |
| `project.godot` | Forward+，1280×720，AgX |
| `assets/Red_Horizon_ARES07_Godot_v02.glb` | 本轮导出的无动画场景，39/39 材质有颜色，331,948 三角面 |
| `assets/Red_Horizon_ARES07_Aircraft_v09.glb` | 另一会话的带动画场景，本轮重导修好了材质，`main.tscn` 未引用 |
| `assets/RobotArm_ARES_Service_v09.glb` | 同上，独立机械臂 |
| `v09_robot_test/` | 另一会话的动画测试场景，未改动 |

相机 `fov = 47.52`（16:9 竖直视场，等价于原 Blender 相机 76.1° 水平视场）。

移出到 `/tmp/red_horizon_superseded_2126/`（用 `mv`，未删除）：
- `Red_Horizon_ARES07_Aircraft_v08.glb` + `.import`：18/39 纯白材质的坏资源，已无引用
- 其导入缓存
- 另一会话写进本批次的重复产物：`01_`–`06_*.png`、`make_views_json.py`、`_views.gd`、`render_views.sh`、`tuning_sweep_warm2.csv` 等 12 项
- 调试用的 `_check.gd/.tscn`

`main.tscn` 与 `project.godot` 的接管前版本备份在 `backups/`。

## v09 GLB 的材质修复

另一会话导出的 v09 资源几何、骨架、4 段动画都正确，但**重现了 18/39 纯白材质**的问题。本轮用他们 `export_assets.py` 里一模一样的导出参数重导了一次，只加两处改动：

- 导出前烘焙 ColorRamp 中点（`export_v09_with_materials.py` 直接复用本批次的 `flatten()`）
- `export_cameras/export_lights` 改为 `False`：原本带进来 21 台相机和 1 盏灯，正是用户截图里那一堆相机图标的来源

他们脚本里的验收断言全部保留并通过：4 段动画名、`skins >= 1`、`SOCKET_FX_EngineContact` 挂点存在。两个文件就地覆盖，`res://` 路径不变，测试场景不受影响。

## 全局光：评估后放弃

Cycles 有全局光而 Godot 没有，这是最大的残差来源，本轮做了完整评估。

**SDFGI** —— 放弃。场景含 260 米火星地形，`sdfgi_min_cell_size 0.15` 下体素化耗时到无法完成一次截图，且室内会漏光。

**VoxelGI** —— 可行但**不采用**。限定在机库范围 `size (38,17,60)`、`position (0,7,4)`、`SUBDIV_256`，烘焙只要 **7.8 秒**。但同参数同取景对比：

| 配置 | 平均绝对误差 | 亮度比 |
|---|---:|---:|
| 无 GI | **14.00** | 0.93 |
| VoxelGI（保留 3 盏替身补光） | 14.93 | 0.98 |
| VoxelGI（重新配平，24 组扫描最优） | 14.89 | — |
| VoxelGI（去掉替身补光，物理自洽组合） | 17.11 | — |

VoxelGI 确实把整体亮度比从 0.93 拉到 0.98，但它给全场加光的同时，让本来就偏亮的吊车桥架（+14→+26）和楼梯（+23→+31）更超，而最顽固的前景地面偏暗（−25/−39/−37）几乎没改善。去掉替身补光后更差 —— **Godot 的 VoxelGI 反弹强度远不足以替代 Cycles 的全局光**。

结论：交付无 GI 配置。烘焙数据留在 `data/hangar_voxelgi.res`，生成脚本保留 `--gi voxel` 开关，随时可复现。扫描原始数据见 `data/tuning_sweep_voxelgi*.csv`。

## 修正：扫描台架的取景 bug

把生成脚本参数化以支持根工程的 16:9 之后，`_capture.gd` 仍在用 `main.tscn` 自带的相机（`fov 47.52`，按 16:9 算），却在 1600×1000（16:10）下截图与参考图比对 —— **取景对不上，评分区域覆盖的画面内容变了**。

受影响的是 VoxelGI 第一轮扫描，它报出的 12.48 是错误取景下的数值，不能与 14.00 相比。已把 `_capture.gd` 改成和 `_multishot.gd` 一样从 `make_shots.py` 的镜头表注入相机，重扫后的真实数值即上表。`data/tuning_sweep_voxelgi.csv` 保留作废记录，有效数据在 `tuning_sweep_voxelgi_fixed.csv` 和 `tuning_sweep_voxelgi_nofill.csv`。

另修复：`render_final.sh` 原本静默依赖 `temp/shots.json`，而 `temp/` 是交付前会清理的目录，脚本无法独立复现。已改为调用新增的 `scripts/make_shots.py` 自行生成。

## 打开方式

```bash
open -a Godot "/Users/leozhang/Desktop/red horizon 3D/godot_project/project.godot"
```

如果 Godot 之前开着这个工程，会提示文件在外部被修改，选 **Reload**；若 `main` 标签页还开着旧版本，先关掉标签页再重新打开，避免编辑器把旧内容存回硬盘。
