# 火星地表 Zion 风格改造：技术计划（实现前）

批次：`outputs/game/systems/mars_terrain/2026-09-13_1637_zion_restyle_plan_v01/`
上一版：`2026-09-12_1824_infinite_terrain_v01`（F5 当前在用）
状态：**计划，待用户确认后才动 `godot_project/`**。本批次所有试验都在 `temp/godot_copy/`（config/name 已改）里做；正式工程受保护文件前后哈希一致（`data/protected_files_before.json` / `_after.json`）。
通俗说明页：`previews/zion_restyle_plan.html`，已发布到 https://claude.ai/code/artifact/4fc8c08b-00f7-4d64-bcca-4ce4399bb2d8 。

## 0. 用户已拍板（2026-09-13 16:40）

| 项 | 决定 |
|---|---|
| 目标 | 模仿两张照片（Bryce 侵蚀土丘、Zion Checkerboard Mesa 砂岩坡）的**地形与色彩**；不要树；去掉明显、重复的波纹；增强随机性 |
| 天空与光照 | **只改地形**。`main.tscn` 的天空、太阳、环境雾、机库室内光一律不动 |
| 陨石坑 | **保留少量、做淡** |
| 种子 | 仍用 20260912。形状函数整个换掉，门外景色会整体变化 |

待拍板（说明页 §需要你拍板）：① 配色 R+（推荐）/ R；② 接受“比照片暗一档、偏橙”（推荐）/ 地形单独提亮；③ 砂岩只留层理细纹、去掉裂缝（推荐）/ 都不要。

## 1. 改动范围

只动 `godot_project/场景/火星地表/`：

| 文件 | 改动 |
|---|---|
| `mars_terrain_generator.gd` | 用原型（`workfiles/prototype/zion_generator.gd`）替换 `sample()`、`_color()`、陨石坑层、石块布置；`build_chunk()` 增加按 LOD 归一的顶点凹度；公开接口不变 |
| `mars_terrain.gdshader` | 用原型 fragment：层理细纹（拉伸噪声等值线、两组方向按 ~180 m 区块切换）、低对比色调/颗粒；地形自己的雾更通透。裂缝按拍板结果删除或保留 |
| `mars_rock.gdshader`（新） | 石块共用地形的雾 |
| `mars_terrain_settings.gd` | 删掉 `dune_height`、`dune_wavelength`、`wind_direction_deg` 和 v01 五色；新增三组参数（§6） |
| `default_mars_terrain.tres` | 仍只存非默认值（种子、替换开关） |
| `mars_terrain_streamer.gd` | 石块材质改用 `mars_rock.gdshader`；雾参数同步到石块材质。`generator` 保持强类型（原型副本里改成无类型导致 := 推断失败，见 ERROR_LOG fad1b32168ad） |
| `README.md` | 参数表同步 |

**不动**：`main.tscn`、`hangar_intro_3d.tscn`、`hangar_intro_3d.gd`、`free_flight_3d.gd`、`boarding_*`、`preflight_3d.gd`、`场景/机库外观/`（其风向袋注释提到 35° 风向，只是注释，无代码依赖）。

**接口不变**：`height_at(x, z)`（`free_flight_3d.gd:86–118` 每个物理子步调用 2+N 次）、`shift_origin()` / `origin_shifted`、`regenerate()`、`get_stats()`、平地区 `flat_zones` 与 `flat_height = -0.2`、碰撞层 1、150 m 碰撞半径。

## 2. 地形形状（原型 r4）

全部是域扭曲噪声（350 m 大扭曲 + 55 m 中扭曲），没有任何固定周期剖面；v01 锯齿沙丘整段删除。

| 地貌 | 做法 | 尺度 |
|---|---|---|
| 大起伏 | 原丘陵噪声 × 0.6 | 2.5 km 波长，约 ±36 m |
| 侵蚀土丘 + 冲沟 | 平滑绝对值 `_sabs(n, e)` 三档（260 m 两倍频 e=0.05 再 ^0.8 / 83 m e=0.10 / 29 m e=0.18），小档在大丘上加深 | 丘高 5–25 m |
| 砂岩穹丘 | fbm 正瓣圆顶化 `1-(1-u)^2`；几何节理已删除（r3：2 m 网格表现不了，串珠） | 200–500 m 宽，≤ 55 m |
| 台地 | 四级台阶，每区级高 22–40 m，立面 smoothstep(0.82, 0.97) | 离机库 900 m 外 |
| 干河床 | U 形缓坡（`pow(1-smoothstep(0, 1.4w, |n|), 1.6)`），宽度沿程 0.02–0.085、时有时无 | 10–60 m |
| 峡谷 | v01 平底峡谷，宽度沿程变化 | 深 45 m |
| 陨石坑 | 只留大（640 m 格，×0.3）、中（180 m 格，×0.105）两层；深度系数 0.12；坑缘 smin k=0.4 | 175 个 / 100 km² |
| 区域 | 砂岩/土丘按 4.2 km 混合（42% / 58%）；局部起伏倍数 0.35–1.15 | — |

## 3. 颜色

- 岩层色带：层坐标 = 高度 + 0.0035x − 0.0021z + 5 m 噪声；1-D 噪声（6.5 m）查 5 色，分界 0.30/0.43/0.55/0.66，过渡宽 0.03。
- 碎屑：平地、谷底、河床、坑底；陡坡露色带。砂岩：下部 slick_low → 穹顶 slick_high。区域 ±6% 冷暖偏移。
- 凹度（烘焙）：拉普拉斯 / 每 LOD 参考值（0.15/0.11/0.075/0.055，按 r1 probe 各档 p90 定）。凹处谷底偏向碎屑色（照片 1 谷底是浅色），陡的凹壁才偏 gully 色，整体只压暗 6%；凸处提亮 5%。
- **配色**：`data/palette_Rp.json`（推荐）或 `palette_R.json`，sRGB 反照率，由 `scripts/make_palettes.py` 从照片色板生成（§7.2）。

## 4. 着色器

- 4096 m 周期规则不变（`wn(p, N)`、各轴周期的 `wn2(p, vec2)`）。
- 层理：`mix(wn2(47,331), wn2(331,47), 区块权重) × 14 + 小扰动` 的等值线，线宽 0.07 + 1.5·fwidth，`fwidth > 0.25` 起淡出，260 m 外消失；强度 0.22，只在砂岩（顶点色 alpha）。
- 裂缝：原型 r4 为两组拉伸噪声零线、强度 0.12，近看仍绕圈像涂鸦 → 推荐删除。
- 空气：`haze_scale 0.45`、`haze_sky_mix 0.55`，只作用于地形与石块材质；视距边缘仍融进天空（v01 做法不变）。

## 5. 石块

0.15–1.35 m 碎石（1.5% 概率 3 倍大块），90 候选/块，按 `(1-碎屑)(1-0.8·砂岩)` 留存；平地区 30 m 内不放。材质 `mars_rock.gdshader`，反照率取调色板 `rock`。

## 6. 新参数（Inspector 可调）

- 地貌：`badland_height`、`dome_height`、`landform_region_size`、`relief_variation`、`wash_depth`、`mesa_step_min/max`
- 岩层颜色：`band_colors`（5）、`band_edges`、`debris_color`、`slick_low_color`、`slick_high_color`、`gully_color`、`rock_color`、`cavity_strength`
- 空气：`haze_scale`、`haze_sky_mix`；着色器：`stripe_strength`（`joint_strength` 视拍板）
- 陨石坑：`crater_density`、`crater_max_radius`，新增 `crater_depth`

## 7. 可行性测量（本批次）

### 7.1 重复度（`data/spectral_repetition_r4.json`、`renders/comparison/heightmap_repetition_r4.png`）

1 km × 1 km、2 m 网格；60 m 高斯高通，Hann 窗口并做窗口自相关校正，取 40–300 m 内、中心瓣以外的二维自相关最大值。

| 地块 | v01 | 原型 r4 |
|---|---|---|
| v01 沙丘最多处（−14400, −16000） | 0.49 | 0.25 |
| 原型土丘区 | 0.48 | 0.25 |
| 原型砂岩区 | — | 0.21 |

走过的弯路：一维沿风向自相关（probe r1）旧沙丘只有 0.12（相位漂移把周期平均掉）；频谱集中度、环峰两种指标也把旧沙丘排成“最不重复”。二维自相关第二峰与山体阴影图一致，作为验收指标。

### 7.2 灯光与颜色（`data/albedo_solution_chart_r2.json`、`data/palette_summary.json`）

- 反照率 1.0 平放，原灯光下渲染成 sRGB **(0.706, 0.490, 0.361)**；v01 的 dust 色渲染成 (0.346, 0.080, 0.002)。
- 照片地面色（晒到太阳的像素，`data/photo_palette.json`）几乎全部超出可达范围，蓝通道最紧。→ 不改天空和太阳时，地面必然比照片暗一档、偏橙。
- 四套配色：P（反推色相，需偏蓝反照率）渲染发灰发绿；W（半补偿、提亮）色带消失；R（照片色直接当反照率，奶白层峰值 0.95）色带清楚、偏橙；**Rp**（R 的色带与砂岩下部色度 ×1.35）色带最明显。
- 验证：R/Rp 20 块色卡实拍 vs 预测，平均误差 0.019、最大 0.034。r3 的两个 0.11–0.14 误差是倾斜色卡在屏幕上挡住了第一排色卡（`renders/concept/chart_verifypal_r3.png`），不是模型误差；r4 带色卡时不再放倾斜色卡。

### 7.3 成本（`data/probe_r4.json`、`data/capture_v01_r4.json` / `capture_zion_r4Rp.json`）

| 项 | v01 | 原型 r4 |
|---|---|---|
| LOD0 地块生成（后台线程，16 块均值） | 8.24 ms | 12.65 ms（+54%） |
| LOD1 / LOD2 / LOD3 | 2.45 / 0.70 / 0.27 ms | 3.69 / 1.02 / 0.35 ms |
| `height_at` | 10.59 µs | 6.94 µs |
| 陨石坑 / 100 km² | 11,200 | 175 |
| 每帧（1280×720，7 机位） | 8.32–8.53 ms | 8.33–8.44 ms（120 Hz 封顶，无可测差别） |
| 可见图元（野外机位） | 0.11–0.13 M | 0.16–0.19 M |
| 阴影绘制调用（野外） | 10–24 | 14–39（石块 LOD0 投影） |

其他：确定性、线程一致、LOD0 接缝 0 m、平地区高度 −0.2 均通过（probe 0 失败）。陡坡（>0.35）占比 24.1%（v01 25.1%），悬崖（>1.0）4.1%（v01 2.1%）；高度 p1/p50/p99 = −30.5 / 15.2 / 103.1 m（v01 最高 188 m 的山脉换成台地）。

## 8. 验证计划（实现批次）

1. `--check-only` 逐个脚本；`validate_terrain_unit.gd` 沿用（确定性、线程一致、接缝、裙边、平地区、`height_at` 与网格一致、MultiMesh 布局），“不重复”检查换成 §7.1 的二维自相关（阈值：各地貌 < 0.30）。
2. `validate_terrain_stream.gd`：LOD 切换、碰撞、原点平移（层理细纹用 `wn2` 周期规则，平移后连续）、1000 km 远点。
3. F5 场景回归：飞行会话当前的出库与自由飞行脚本，在副本里 A/B（v01 地形 / 新地形），特别是地形高度保护（`free_flight_3d.gd:115–118`）。
4. 截图：本批次同一组机位、同一分辨率；测地面平均色与 `palette_summary.json` 的预测比较；机库室内不看门的机位逐像素不变。
5. 性能：同机位绘制调用、图元、帧时间；高速（45 m/s）低空飞行时 LOD0 地块的出现延迟。
6. 所有命令经 `tools/project_journal.py run`（命令链写成 bash 脚本、参数加引号，见 ERROR_LOG baf6f37a79da）。

## 9. 风险与限制

- **亮度上限**是灯光决定的，不是配色能解决的；如果用户看了实机仍嫌暗，唯一有效的办法是改天空/太阳（涉及机库室内，需另行拍板）。
- LOD0 生成 +54%：在 M4、自动并行数下仍远低于飞行跨越一块地的时间（45 m/s 跨 128 m 约 2.8 s），但更慢的机器上高速低飞可能看到细块晚到。实现批次测飞行中的队列长度。
- 近看（< 30 m）地面平滑，没有照片 1 的碎石颗粒和冲刷小沟；需要细节纹理或贴花，另开任务。
- 层理细纹 260 m 外淡出，飞高看不到；这是为了避免摩尔纹。
- 参照照片原图已从桌面消失，本批次只存有 500 px 缩略图（`backups/reference_photos/`，原图 SHA-256 记在 `protected_files_before.json`）。
- 形状全换：门外视野整体改变；另一会话的机库外观停机坪、风向袋都在平地区内，不受影响。
