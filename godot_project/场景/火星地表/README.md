# 火星无限地表（v02：Zion / Bryce 风格）

这个节点以当前镜头为中心生成火星地表：镜头走到哪里，地形就生成到哪里。它按种子计算，同一个种子永远是同一个世界。

v02（2026-09-13）按两张参照照片（Bryce 侵蚀土丘、Zion Checkerboard Mesa 砂岩坡）改了地形和配色：
- v01 那种每 90 米重复一次的沙丘波纹已删除，所有起伏都是随机噪声，没有固定周期。
- 地貌有侵蚀土丘和冲沟、砂岩穹丘、带岩层色带的台地、U 形干河床、峡谷，还有少量淡化的陨石坑。没有树。
- 颜色用照片里的岩石色当本色，再把岩层之间的色差加大 35%（方案 R+）。天空、太阳和机库灯光没有改，所以地面会比照片暗一档、偏橙；这是灯光决定的，不是配色能改的。
- 砂岩上近看有交错层理细纹，没有裂缝。

和以前一样：
- 已接入 F5 机库场景：`场景/机库开场3D/hangar_intro_3d.tscn` 下的 `MarsTerrain` 节点。
- 门外的旧沙地平板和 20 座尖山由新地形接管，隐藏时连同碰撞一起去掉。开关是 `replace_hangar_patch`。
- 机库一圈和门前 80 × 200 米的起飞平地保持平坦，高度 −0.2 米。离机库 900 米以内起伏逐渐变小，台地和峡谷不出现。
- 远处的地面会慢慢融进天空色，看不到地形的尽头。
- 地形不投射阴影（开关 `terrain_casts_shadows`），冲沟和谷底的明暗是算进颜色里的。

## 怎么改参数

在 Godot 里双击 `default_mars_terrain.tres`，在右边的 Inspector 里修改，保存后重新运行生效。

| 分组 | 参数 | 作用 |
|---|---|---|
| 世界 | `world_seed` | 世界种子，默认 20260912 |
| 世界 | `random_seed_each_run` | 打开后每次启动随机一个新世界 |
| 地块与视距 | `view_distance`、`lod_distances`、`lod_resolutions`、`collision_distance` | 视距、近细远粗的分档、碰撞范围 |
| 地形形状 | `hill_height`、`hill_wavelength` | 大起伏的高度和波长 |
| 地形形状 | `landform_region_size`、`relief_min`、`relief_max` | 土丘区和砂岩区的连片大小；同类地貌各处起伏的倍数范围 |
| 地形形状 | `badland_height`、`dome_height` | 侵蚀土丘、砂岩穹丘的高度 |
| 地形形状 | `region_size`、`mesa_coverage`、`mesa_step_min/max` | 台地的分布和每级高度 |
| 地形形状 | `wash_depth`、`canyon_depth`、`canyon_coverage` | 干河床和峡谷 |
| 地形形状 | `crater_density`、`crater_max_radius`、`crater_depth` | 陨石坑数量（1.0 约每平方公里 1.7 个）、大小、深浅 |
| 地形形状 | `detail_height`、`home_calm_radius` | 小起伏；机库周围的平缓盆地半径 |
| 岩层颜色 | `band_colors`、`band_edges`、`band_thickness` | 五种岩层色、分界和平均厚度 |
| 岩层颜色 | `debris_color`、`slick_low_color`、`slick_high_color`、`gully_color`、`rock_color` | 碎屑、砂岩下部/穹顶、冲沟壁、碎石的颜色 |
| 岩层颜色 | `cavity_strength`、`region_tint` | 凹凸明暗强度；相邻区域冷暖偏移 |
| 空气与细纹 | `haze_scale`、`haze_sky_mix` | 地形近处雾的浓度和颜色（越小越通透） |
| 空气与细纹 | `stripe_strength` | 砂岩层理细纹深浅，0 = 不画 |
| 岩石 | `rock_density`、`rock_max_size` | 碎石数量和大小 |
| 机库衔接 | `replace_hangar_patch`、`flat_zones`、`flat_height`、`blend_distance` | 替换旧沙地、平地范围和高度、过渡带宽度 |

几点提醒：

- 改形状或颜色后，整个世界都会变。
- 种子 20260912 写在 `.tres` 里；其余参数都用脚本里的默认值，所以改默认值会直接生效。
- 颜色是 sRGB。岩层色在机库原灯光下验证过：白色在地上最多显示成 (0.71, 0.49, 0.36)，调得再亮也不会更亮。

## 给正式飞行

- **跟随**：默认跟随当前视口相机；也可以用 `focus_path` 指定飞机节点。
- **`height_at(x, z)`**：场景坐标处的地表高度（米），飞行防撞在用。v02 比 v01 快（约 7 µs 一次）。
- **原点平移**：`shift_origin(delta)` 加信号 `origin_shifted`，给几十公里以上的长距离飞行用。机库场景目前不启用。
- **其他**：`regenerate(seed)` 换种子重建世界；`get_stats()` 返回地块数、各档数量、队列和耗时。
- **碰撞**：离镜头 150 米内的最细地块带 HeightMapShape3D，碰撞层 1。

## 文件

| 文件 | 作用 |
|---|---|
| `mars_terrain_settings.gd` | 参数资源类 |
| `default_mars_terrain.tres` | 默认参数（只存种子和替换开关） |
| `mars_terrain_generator.gd` | 纯函数地形：高度、地貌、岩层颜色、陨石坑、碎石布置；后台线程共享 |
| `mars_terrain_streamer.gd` | 地块管理：跟随、LOD、后台生成、碰撞、碎石、替换旧沙地 |
| `mars_rock_meshes.gd` | 4 种程序化低多边形岩石 |
| `mars_terrain.gdshader` | 地表着色：顶点色、世界坐标细节噪声、砂岩层理细纹、远处淡出到天空 |
| `mars_rock.gdshader` | 碎石着色，和地面用同一种雾 |
| `mars_terrain.tscn` | 可放进任何关卡的地形节点 |

## 已知限制

- 贴地近看（约 30 米以内）地面是平滑的颜色，还没有碎石颗粒和冲刷小沟。
- 砂岩层理细纹在约 260 米外淡出，飞高了看不到。
- 视距约 1 公里，受镜头 900 米可视距离和雾的限制。
- 距原点约 1000 公里以外，地形细节会逐渐变粗（小数精度限制）。

计划和测量见 `outputs/game/systems/mars_terrain/2026-09-13_1637_zion_restyle_plan_v01/`，实现和验证见 `…/2026-09-13_1804_zion_restyle_v02/`。
